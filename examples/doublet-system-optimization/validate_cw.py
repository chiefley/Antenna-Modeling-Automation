"""Check selected systems on nearby representative CW frequencies."""
import antenna_solver as a
import system_search as s
import csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
a.base=base/'cw-validation'
a.bands=[('80',3.50),('80',3.55),('80',3.60),('60',5.357),('40',7.00),('40',7.05),('40',7.10),('30',10.10),('30',10.12),('30',10.15),('20',14.00),('20',14.05),('20',14.07),('17',18.068),('17',18.08),('17',18.10),('15',21.00),('15',21.05),('15',21.07),('12',24.89),('12',24.92),('12',24.93),('10',28.00),('10',28.05),('10',28.10)]
configs=[('previous',146.,450,1),('min-peak-Z',144.75,398,1),('compromise',148.5,591,1),('practical-600',148.5,600,1),('practical-600-4to1',148.5,600,4),('lowest-loss',143.,600,1)]
loads={}
with ThreadPoolExecutor(max_workers=4) as ex:
    for agg,details in ex.map(lambda l:a.solve(l,321),sorted({l for _,l,_,_ in configs})):loads[float(agg['length'])]=details
summaries=[]; bands=[]
for label,length,z0,ratio in configs:
    agg,detail=s.evaluate(length,loads[length],z0,ratio);summaries.append(dict(label=label,**agg));bands.extend(dict(label=label,**d) for d in detail);print(label,agg,flush=True)
s.write('cw-validation.csv',summaries);s.write('cw-validation-bands.csv',bands)
