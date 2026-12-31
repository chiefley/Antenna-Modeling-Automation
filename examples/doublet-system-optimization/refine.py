"""Refine the leading regions and verify selected configurations."""
import system_search as s
import antenna_solver as a
from concurrent.futures import ThreadPoolExecutor
import json, math
from pathlib import Path
base=Path(__file__).resolve().parent
a.base=base/'nec-refinement'
loads=s.load_reference()
# Refine the leading magnitude/loss compromise region, plus the other objective regions.
lengths=sorted({round(x+q*.25,2) for x in (108,134,138,144,146,148,170) for q in range(-4,5) if 70<=x+q*.25<=170 and x+q*.25 not in loads})
print('new NEC lengths',len(lengths),flush=True)
with ThreadPoolExecutor(max_workers=4) as ex:
    for idx,(agg,detail) in enumerate(ex.map(lambda length:a.solve(length,321),lengths)):
        loads[float(agg['length'])]=detail
        if (idx+1)%5==0:print('new',idx+1,'/',len(lengths),flush=True)
s.write('refined-antenna-inputs.csv',[r for k in sorted(loads) for r in loads[k]])
# Electrical refinement on all antenna data, 1-ohm increments.
rows=[]
for length,load in sorted(loads.items()):
    for z0 in range(300,601):
        for ratio in (1,4):rows.append(s.evaluate(length,load,z0,ratio)[0])
s.write('refined-system.csv',rows)
print('refined candidates',len(rows),flush=True)
# Compare separate minimax objectives and a relative-regret compromise (worst of normalized peak magnitude and loss).
feasible=[r for r in rows if r['ratio']==1 and r['min_R']>=50 and r['max_loss']<=1]
minz=min(feasible,key=lambda r:r['max_Z']); minl=min(feasible,key=lambda r:r['max_loss']); minv=min(feasible,key=lambda r:r['max_V100'])
zmin=minz['max_Z']; lmin=minl['max_loss']
score=lambda r:max(r['max_Z']/zmin,r['max_loss']/lmin)
comp=min(feasible,key=score)
alt4=[r for r in rows if r['ratio']==4 and r['min_R']>=25 and r['max_loss']<=1]
alt4best=min(alt4,key=lambda r:r['max_Z'])
maxr4=max((r for r in rows if r['ratio']==4),key=lambda r:r['min_R'])
for label,r in [('minZ',minz),('minV',minv),('minLoss',minl),('compromise',comp),('4:1 minZ floor25',alt4best),('4:1 max minR',maxr4)]:print(label,r,flush=True)
# Select final configurations; 148ft and nominal rounded Z0 may be practical.
configs={'previous':(146.,450,1),'min-peak-Z':(minz['length'],minz['Z0'],1),'min-peak-voltage':(minv['length'],minv['Z0'],1),'min-peak-loss':(minl['length'],minl['Z0'],1),'compromise':(comp['length'],comp['Z0'],1),'practical':(148.,575,1),'practical-4to1':(148.,575,4),'4to1-floor25':(alt4best['length'],alt4best['Z0'],4),'4to1-max-minR':(maxr4['length'],maxr4['Z0'],4)}
lengths=sorted({l for l,z,r in configs.values()});out={}
with ThreadPoolExecutor(max_workers=4) as ex:
    for agg,details in ex.map(lambda l:a.solve(l,641),lengths):out[float(agg['length'])]=details
s.write('final-antenna-inputs.csv',[r for k in sorted(out) for r in out[k]])
final=[]; bands=[]
for label,(length,z0,ratio) in configs.items():
    aggregate,detail=s.evaluate(length,out[length],z0,ratio);alt,alt_detail=s.evaluate(length,out[length],z0,ratio,.4)
    final.append(dict(label=label,**aggregate,max_loss40=alt['max_loss'],min_R40=alt['min_R']))
    for d,dalt in zip(detail,alt_detail):bands.append(dict(label=label,**d,loss40=dalt['loss'],R_tuner40=dalt['R_tuner'],X_tuner40=dalt['X_tuner']))
s.write('final-configurations.csv',final);s.write('final-bands.csv',bands)
print('FINAL',json.dumps(final,indent=2),flush=True)
