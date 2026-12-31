"""Search antenna length, open-wire impedance, and ideal balun impedance ratio."""
import csv, math, cmath, pathlib, json, collections
import antenna_solver as ant
base=pathlib.Path(__file__).resolve().parent
min_r_target=50.0
mu0=ant.mu0; eps0=ant.eps0; c=ant.c; la=ant.la; lb=ant.lb; er=ant.er
p=(1-1/er)*math.log(lb/la); K=math.sqrt(mu0/eps0)/math.pi
length_m=75*.3048

def geometry(Z0):
    A=(p+math.sqrt(p*p+4*(Z0/K)**2))/2
    L=mu0/math.pi*A; C=math.pi*eps0/(A-p); frac=math.log(lb/la)/er/(A-p)
    return L,C,frac,2*la*math.cosh(A),1/(c*math.sqrt(L*C))

def line(f,ZL,Z0,sigma_fraction=1.0):
    L,C,frac,spacing,vf=geometry(Z0); f*=1e6; w=2*math.pi*f
    R=math.sqrt(math.pi*f*mu0/(5.8e7*sigma_fraction))/(math.pi*la);G=w*C*.0002*frac
    zs=R+1j*(w*L+R); ys=G+1j*w*C; gamma=cmath.sqrt(zs*ys); zc=cmath.sqrt(zs/ys)
    ch=cmath.cosh(gamma*length_m); sh=cmath.sinh(gamma*length_m)
    v=ch*ZL+zc*sh; i=sh*ZL/zc+ch; zin=v/i; pin=(v*i.conjugate()).real
    assert pin>=ZL.real>0 and zin.real>0
    return zin,10*math.log10(pin/ZL.real)

def evaluate(length,load_rows,Z0,ratio,conductivity=1.0):
    details=[]
    for r in load_rows:
        f,r0,x0=float(r['f_MHz']),float(r['R']),float(r['X']); zb,loss=line(f,complex(r0,x0),Z0,conductivity)
        z=zb/ratio; mag=abs(z); voltage_resistance=mag*mag/z.real; gamma=abs((z-50)/(z+50)); swr=(1+gamma)/(1-gamma)
        details.append(dict(length=length,Z0=Z0,ratio=ratio,conductivity=conductivity,band=r['band'],f_MHz=f,R_ant=r0,X_ant=x0,R_bal=zb.real,X_bal=zb.imag,R_tuner=z.real,X_tuner=z.imag,Z_tuner_mag=mag,loss=loss,delivered_pct=100*10**(-loss/10),VR=voltage_resistance,V100=10*math.sqrt(voltage_resistance),I100=10/math.sqrt(z.real),SWR50=swr,reactance_ratio=abs(z.imag)/z.real))
    _,_,_,spacing,vf=geometry(Z0)
    worst=lambda name:max(details,key=lambda x:x[name]); low=min(details,key=lambda x:x['R_tuner'])
    max_v=worst('V100');max_z=worst('Z_tuner_mag');max_loss=worst('loss');max_swr=worst('SWR50')
    agg=dict(length=length,drop=max(0,(length-100)/2),Z0=Z0,ratio=ratio,spacing_in=spacing/.0254,VF=vf,min_R=low['R_tuner'],min_R_band=low['band'],max_Z=max_z['Z_tuner_mag'],max_Z_band=max_z['band'],max_V100=max_v['V100'],max_V_band=max_v['band'],max_I100=10/math.sqrt(low['R_tuner']),max_SWR=max_swr['SWR50'],max_XR=worst('reactance_ratio')['reactance_ratio'],max_loss=max_loss['loss'],max_loss_band=max_loss['band'],mean_loss=sum(d['loss'] for d in details)/len(details))
    return agg,details

def load_reference():
    # Select finest available NEC calculation for each antenna length.
    groups={}
    for name in ['coarse','fine','final']:
        by=collections.defaultdict(list)
        with (base/f'reference-{name}-bands.csv').open(newline='') as f:
            for row in csv.DictReader(f):by[float(row['length'])].append(row)
        groups.update(by)
    assert all(len(rows)==9 for rows in groups.values())
    return groups

def write(name,rows):
    with (base/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def select(rows,limit=50):
    good=[r for r in rows if r['min_R']>=limit]
    if not good: return {}
    lowloss=[r for r in good if r['max_loss']<=1] or good
    # Separate objectives, with explicit 50 ohm R floor and 1 dB loss screen for stress candidates.
    return {'min_peak_Z':min(lowloss,key=lambda r:r['max_Z']), 'min_peak_voltage':min(lowloss,key=lambda r:r['max_V100']), 'min_peak_loss':min(good,key=lambda r:r['max_loss']), 'min_mean_loss':min(good,key=lambda r:r['mean_loss']), 'most_R':max(lowloss,key=lambda r:r['min_R'])}

if __name__=='__main__':
    loads=load_reference(); rows=[]
    # Fast electrical grid over the cached NEC antenna solutions.
    for length,load in sorted(loads.items()):
        for z0 in range(300,601,5):
            for ratio in [1,4]:rows.append(evaluate(length,load,z0,ratio)[0])
    write('coarse-system.csv',rows)
    print('lengths',len(loads),'candidates',len(rows),flush=True)
    for ratio in [1,4]:
        subset=[r for r in rows if r['ratio']==ratio]; good=[r for r in subset if r['min_R']>=50]; print('ratio',ratio,'feasible',len(good),'max min R',max(r['min_R'] for r in subset),flush=True)
        for k,v in select(subset).items():print(k,v,flush=True)
        print('unconstrained min voltage',min(subset,key=lambda r:r['max_V100']),flush=True)
        print('unconstrained min Z',min(subset,key=lambda r:r['max_Z']),flush=True)
    print('all',select(rows),flush=True)
