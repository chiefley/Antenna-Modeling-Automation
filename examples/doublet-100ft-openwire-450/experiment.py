"""Exploratory quasi-TEM RLGC model for 450-ohm open-wire line, Wireman #532."""
import csv, math, cmath
from pathlib import Path
base=Path(__file__).resolve().parent
mu0=4e-7*math.pi; c=299792458.; eps0=1/(mu0*c*c)
a=0.0445*0.0254/2; b=0.090*0.0254/2
# Manufacturer diameters; nominal polyethylene properties (not measured).
er=2.3; tan_delta=0.0002; length=75*0.3048; nominal_Z=450.
sigma_cu=5.8e7
# For well separated round conductors, the local jacket correction to potential
# coefficient is p. Magnetic field inductance uses original conductor radius.
p=(1-1/er)*math.log(b/a)
K=math.sqrt(mu0/eps0)/math.pi
A=(p+math.sqrt(p*p+4*(nominal_Z/K)**2))/2
spacing=2*a*math.cosh(A)
L=mu0/math.pi*A; C=math.pi*eps0/(A-p)
VF=1/(c*math.sqrt(L*C))
fill_factor=(math.log(b/a)/er)/(A-p)
print(f'Center spacing {spacing*1000:.3f} mm ({spacing/0.0254:.4f} in), VF {VF:.5f}, L={L*1e6:.4f} uH/m C={C*1e12:.4f} pF/m, electric energy fraction {fill_factor:.5f}')

def solve(f_MHz,ZL,conductivity_fraction=1.0):
    f=f_MHz*1e6; w=2*math.pi*f
    # Round-conductor skin resistance, both wires, using conductor envelope.
    # Bulk effective conductivity scenarios are not measured RF properties.
    Rs=math.sqrt(math.pi*f*mu0/(sigma_cu*conductivity_fraction))
    R=Rs/(math.pi*a)
    G=w*C*tan_delta*fill_factor
    # Surface impedance in strong skin-effect approximation: Rs(1+j).
    Zseries=R+1j*(w*L+R)
    Yshunt=G+1j*w*C
    gamma=cmath.sqrt(Zseries*Yshunt)
    Zc=cmath.sqrt(Zseries/Yshunt)
    ch=cmath.cosh(gamma*length); sh=cmath.sinh(gamma*length)
    Vin=ch*ZL+Zc*sh; Iin=sh*ZL/Zc+ch
    Zin=Vin/Iin
    pin=(Vin*Iin.conjugate()).real; pout=ZL.real
    assert pin>=pout>0
    # Independent numerical power-loss balance, integrate local R|I|^2+G|V|^2.
    N=2048; h=length/N; integrated=0.0
    for k in range(N+1):
        x=k*h
        v=cmath.cosh(gamma*x)*ZL+Zc*cmath.sinh(gamma*x)
        i=cmath.sinh(gamma*x)*ZL/Zc+cmath.cosh(gamma*x)
        weight=1 if k in (0,N) else (4 if k%2 else 2)
        integrated+=weight*(R*abs(i)**2+G*abs(v)**2)
    integrated*=h/3
    assert math.isclose(pin-pout,integrated,rel_tol=1e-7,abs_tol=1e-8)
    loss=10*math.log10(pin/pout)
    matched=20/math.log(10)*gamma.real*length
    # Check a line terminated in its complex characteristic impedance.
    vm=ch*Zc+Zc*sh; im=sh+ch
    assert abs(10*math.log10((vm*im.conjugate()).real/Zc.real)-matched)<1e-9
    # For lossless RLGC, the net input power equals net output power.
    ch0=math.cos(w*math.sqrt(L*C)*length); sh0=1j*math.sin(w*math.sqrt(L*C)*length)
    v0=ch0*ZL+nominal_Z*sh0; i0=sh0*ZL/nominal_Z+ch0
    assert abs((v0*i0.conjugate()).real-pout)<1e-8
    return dict(Rbal=Zin.real,Xbal=Zin.imag,matched=matched,loss=loss,delivered_pct=100*pout/pin,R_ohm_m=R,G_S_m=G,VF=c**-1*w/gamma.imag,Zc_R=Zc.real,Zc_X=Zc.imag)
rows=[]
with (base/'reference-275ohm-results.csv').open(newline='') as src:
    for r in csv.DictReader(src):
        f=float(r['f_MHz']); z=complex(float(r['R']),float(r['X']))
        cu=solve(f,z); alt=solve(f,z,.4)
        row=dict(band=r['band'],f_MHz=f,R=z.real,X=z.imag,loss_275=float(r['loss']),Rbal_275=float(r['Rbal']),Xbal_275=float(r['Xbal']),**cu,**{f'{k}_40pct':v for k,v in alt.items()})
        rows.append(row)
        print(f"{r['band']:>2} {f:6.3f} {z.real:7.1f} {z.imag:+8.1f} | {cu['Rbal']:7.1f} {cu['Xbal']:+8.1f} | {cu['matched']:.3f} {cu['loss']:.3f} {alt['loss']:.3f} {cu['delivered_pct']:5.1f}% | {float(r['loss'])-cu['loss']:+.3f} | alt Z {alt['Rbal']:.1f} {alt['Xbal']:+.1f}")
with (base/'results.csv').open('w',newline='') as out:
    writer=csv.DictWriter(out,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)

