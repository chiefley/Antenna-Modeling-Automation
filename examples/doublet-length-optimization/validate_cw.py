"""Check nearby practical cut lengths on representative lower-band CW subranges."""
import experiment as e
from pathlib import Path
# These are study frequency samples, not a band plan or allocation statement.
e.bands=[('80',3.50),('80',3.55),('80',3.60),('60',5.357),('40',7.00),('40',7.05),('40',7.10),('30',10.10),('30',10.12),('30',10.15),('20',14.00),('20',14.05),('20',14.07),('17',18.068),('17',18.08),('17',18.10),('15',21.00),('15',21.05),('15',21.07),('12',24.89),('12',24.92),('12',24.93),('10',28.00),('10',28.05),('10',28.10)]
e.base=Path(__file__).resolve().parent/'cw-validation'
for row in e.sweep([100,145,145.5,146,146.5,147],321,'validation'):
    print(row,flush=True)
