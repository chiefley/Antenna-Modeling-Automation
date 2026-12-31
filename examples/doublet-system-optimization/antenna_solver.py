"""Exploratory minimax antenna length search for 450-ohm #532 line."""
import csv, math, cmath, re, subprocess, pathlib, concurrent.futures, json
base=pathlib.Path(__file__).resolve().parent
engine=pathlib.Path(r'C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe')
bands=[('80',3.55),('60',5.357),('40',7.05),('30',10.12),('20',14.05),('17',18.08),('15',21.05),('12',24.92),('10',28.05)]
a=.080*.0254/2; b=.120*.0254/2; er=2.3
rad=a*(b/a)**(1-1/er); loads=2e-7*math.log(rad/a)
mu0=4e-7*math.pi; c=299792458.; eps0=1/(mu0*c*c)
la=.0445*.0254/2; lb=.090*.0254/2; p=(1-1/er)*math.log(lb/la)
K=math.sqrt(mu0/eps0)/math.pi; A=(p+math.sqrt(p*p+4*(450/K)**2))/2
L=mu0/math.pi*A; C=math.pi*eps0/(A-p); frac=math.log(lb/la)/er/(A-p)
line_length=75*.3048
num=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?'

def transform(f,z,sigma_fraction=1):
    f*=1e6; w=2*math.pi*f
    R=math.sqrt(math.pi*f*mu0/(5.8e7*sigma_fraction))/(math.pi*la); G=w*C*.0002*frac
    zs=R+1j*(w*L+R); ys=G+1j*w*C; g=cmath.sqrt(zs*ys); Zc=cmath.sqrt(zs/ys)
    ch=cmath.cosh(g*line_length); sh=cmath.sinh(g*line_length)
    v=ch*z+Zc*sh; i=sh*z/Zc+ch
    zin=v/i; pin=(v*i.conjugate()).real; loss=10*math.log10(pin/z.real)
    assert pin>=z.real>0 and zin.real>0
    return zin,loss

def deck_for(length,n):
    horizontal=min(length,100); drop=max(0,(length-100)/2); h=75*.3048; y=horizontal*.3048/2
    geom=f'GW 1 {n} 0 {-y:.8f} {h:.8f} 0 {y:.8f} {h:.8f} {rad:.10g}\n'
    if drop:
        m=max(1,round(n*drop/horizontal)); z=h-drop*.3048
        geom+=f'GW 2 {m} 0 {-y:.8f} {h:.8f} 0 {-y:.8f} {z:.8f} {rad:.10g}\nGW 3 {m} 0 {y:.8f} {h:.8f} 0 {y:.8f} {z:.8f} {rad:.10g}\n'
    deck=f'CM {length:g} ft total, {horizontal:g} ft horizontal, {drop:g} ft drops\nCE\n{geom}GE 1\nGN 2 0 0 0 13 .005\nLD 2 0 0 0 0 {loads:.11g} 0\nEX 0 1 {(n+1)//2} 0 1 0\n'
    for i,(_,f) in enumerate(bands):
        deck+=f'FR 0 1 0 0 {f:g} 0\n'+('PT -1\n' if i==0 else '')+'XQ\n'
    return deck+'EN\n'

def solve(length,n):
    case=base/f'n{n}'/f'length-{length:07.2f}';case.mkdir(parents=True,exist_ok=True)
    (case/'model.nec').write_text(deck_for(length,n),encoding='ascii')
    p=subprocess.run([str(engine),'model.nec','result.out'],cwd=case,capture_output=True,text=True,timeout=90,check=True)
    (case/'console.txt').write_text(p.stdout+p.stderr,encoding='ascii')
    r=(case/'result.out').read_text(); assert 'RUN TIME' in r and 'SOMMERFELD SOLUTION' in r
    fs=[float(f) for f in re.findall(rf'FREQUENCY\s*=\s*({num})\s+MHZ',r)]
    if not all(math.isclose(f,ef,abs_tol=1e-6) for f,(_,ef) in zip(fs,bands)) or len(fs)!=len(bands): raise ValueError(fs)
    tables=r.split('ANTENNA INPUT PARAMETERS')[1:];assert len(tables)==len(bands)
    details=[]
    for table,(band,f) in zip(tables,bands):
        row=next(l for l in table.split('POWER BUDGET')[0].splitlines() if re.match(rf'\s*1\s+{(n+1)//2}\s+1\s',l))
        v=[float(x) for x in re.findall(num,row)];assert len(v)==12,v
        z=complex(v[7],v[8]);assert abs(complex(*v[3:5])/complex(*v[5:7])-z)<.001*abs(z)
        zin,loss=transform(f,z); alt,altloss=transform(f,z,.4)
        magnitude=abs(zin); vnorm=magnitude/math.sqrt(50*zin.real); inorm=math.sqrt(50/zin.real)
        gamma=abs((zin-50)/(zin+50));swr=(1+gamma)/(1-gamma)
        details.append(dict(length=length,segments=n,band=band,f_MHz=f,R=z.real,X=z.imag,Rbal=zin.real,Xbal=zin.imag,Zmag=magnitude,loss=loss,loss40=altloss,voltage_factor=vnorm,current_factor=inorm,SWR50=swr,stress=max(vnorm,inorm)))
    maxmag=max(details,key=lambda d:d['Zmag']); stress=max(details,key=lambda d:d['stress']); swr=max(details,key=lambda d:d['SWR50']); loss=max(details,key=lambda d:d['loss'])
    aggregate=dict(length=length,segments=n,drop=max(0,(length-100)/2),max_Z=maxmag['Zmag'],max_Z_band=maxmag['band'],min_Z=min(d['Zmag'] for d in details),min_R=min(d['Rbal'] for d in details),max_stress=stress['stress'],stress_band=stress['band'],max_SWR=swr['SWR50'],SWR_band=swr['band'],max_loss=loss['loss'],loss_band=loss['band'],mean_loss=sum(d['loss'] for d in details)/len(details))
    return aggregate,details

def write(name,rows):
    with (base/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def sweep(lengths,n,name):
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for k,result in enumerate(ex.map(lambda l: solve(l,n),lengths)):
            results.append(result)
            if (k+1)%5==0: print(name,k+1,'/',len(lengths),flush=True)
    write(name+'.csv',[a for a,d in results]); write(name+'-bands.csv',[b for a,d in results for b in d]); return [a for a,d in results]

if __name__=='__main__':
    coarse=sweep(list(range(70,171,2)),161,'coarse')
    for key in ['max_Z','max_stress','max_loss','max_SWR']:
        print(key,sorted(coarse,key=lambda a:a[key])[:4],flush=True)
    # Fine grid around the top distinct candidate neighborhoods for magnitude or stress.
    seeds={100}
    for key in ['max_Z','max_stress','max_SWR']:
        candidates=sorted(coarse,key=lambda a:a[key]); chosen=[]
        for a in candidates:
            if all(abs(a['length']-x)>=4 for x in chosen): chosen.append(a['length'])
            if len(chosen)==3: break
        seeds.update(chosen)
    lengths=sorted({round(s+j*.5,2) for s in seeds for j in range(-4,5) if 70<=s+j*.5<=170})
    fine=sweep(lengths,321,'fine')
    for key in ['max_Z','max_stress','max_loss','max_SWR']:
        print('FINE',key,sorted(fine,key=lambda a:a[key])[:4],flush=True)
    best={100, *(min(fine,key=lambda a:a[k])['length'] for k in ['max_Z','max_stress','max_SWR'])}
    precise=sweep(sorted(best),641,'final')
    print('FINAL',json.dumps(precise,indent=2),flush=True)
