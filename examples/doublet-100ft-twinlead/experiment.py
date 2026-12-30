import cmath, math, subprocess, re, csv, pathlib
base=pathlib.Path(__file__).parent
engine=pathlib.Path(r'C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe')
bands=[('80',3.55),('60',5.357),('40',7.05),('30',10.12),('20',14.05),('17',18.08),('15',21.05),('12',24.92),('10',28.05)]
atten=[(1,.240),(2,.320),(4,.415),(6,.437),(8,.459),(10,.485),(14,.515),(18,.646),(22,.568),(26,.625),(30,.668)]
a=.080*.0254/2; b=.120*.0254/2; er=2.3
rad=a*(b/a)**(1-1/er); L=2e-7*math.log(rad/a); conductivity=5.8e7*(a/rad)**2
print('radius',rad,'L',L,'sigma equivalent copper',conductivity,flush=True)
num=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][+-]?\d+)?'
def solve(f,n,mode):
    case=base/f'{mode}-{n}-{f:g}';case.mkdir(exist_ok=True)
    d=rad if mode=='coated' else a
    load=f'LD 2 1 0 0 0 {L:.10g} 0\n' if mode=='coated' else ''
    # Ideal conducting wire; dielectric effect modeled by equivalent radius and distributed L.
    deck=f'CM Doublet 100 ft at 75 ft; {mode}\nCE\nGW 1 {n} 0 -15.24 22.86 0 15.24 22.86 {d:.9f}\nGE 1\nGN 2 0 0 0 13 0.005\n{load}EX 0 1 {(n+1)//2} 0 1 0\nFR 0 1 0 0 {f:.6f} 0\nPT -1\nXQ\nEN\n'
    (case/'model.nec').write_text(deck,encoding='ascii')
    p=subprocess.run([str(engine),'model.nec','result.out'],cwd=case,capture_output=True,text=True,timeout=30,check=True)
    (case/'console.txt').write_text(p.stdout+p.stderr,encoding='ascii')
    r=(case/'result.out').read_text(); assert 'RUN TIME' in r and 'SOMMERFELD SOLUTION' in r
    feed=r.split('ANTENNA INPUT PARAMETERS')[1].split('POWER BUDGET')[0]
    row=next(l for l in feed.splitlines() if re.match(rf'\s*1\s+{(n+1)//2}\s+1\s',l))
    v=[float(x) for x in re.findall(num,row)]; assert len(v)==12,v
    z=complex(v[7],v[8]); assert abs((complex(*v[3:5])/complex(*v[5:7]))-z)<.001*abs(z),v
    return z

def db100(f):
    for (f1,d1),(f2,d2) in zip(atten,atten[1:]):
        if f1<=f<=f2: return d1+(d2-d1)*(f-f1)/(f2-f1)
    raise ValueError(f)
def transform(f,z,feet=75,z0=275,vf=.88):
    matched=db100(f)*feet/100
    gl=matched*math.log(10)/20+1j*2*math.pi*f*1e6*feet*.3048/(299792458*vf)
    A=cmath.cosh(gl); B=z0*cmath.sinh(gl); C=cmath.sinh(gl)/z0; D=A
    vin=A*z+B; iin=C*z+D
    zin=vin/iin
    ratio=(vin*iin.conjugate()).real/z.real
    loss=10*math.log10(ratio)
    assert loss>=matched-1e-8
    g=abs((z-z0)/(z+z0)); swr=(1+g)/(1-g)
    return zin,matched,loss,100/ratio,swr
rows=[]
for band,f in bands:
    z1=solve(f,321,'coated'); z=solve(f,641,'coated'); zb=solve(f,161,'bare')
    zin,ml,loss,pct,swr=transform(f,z); zbin,_,bloss,_,_=transform(f,zb)
    row=dict(band=band,f_MHz=f,R=z.real,X=z.imag,Rbal=zin.real,Xbal=zin.imag,matched=ml,loss=loss,delivered_pct=pct,SWR=swr,conv_pct=abs(z-z1)/abs(z)*100,bare_R=zb.real,bare_X=zb.imag,bare_Rbal=zbin.real,bare_Xbal=zbin.imag,bare_loss=bloss)
    rows.append(row); print(row,flush=True)
with (base/'results.csv').open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
