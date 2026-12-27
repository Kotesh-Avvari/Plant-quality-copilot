import csv,random
from datetime import date,timedelta
rng=random.Random(42)
lines=["SPR4.1","SPR8","FS1","ESA4.0"]; shifts=["A","B","C"]; defects=["scratch","dent","misalignment","contamination","crack","torque_failure"]
rows=[]
for d in range(180):
 day=date(2026,7,1)+timedelta(days=d)
 for line in lines:
  for shift in shifts:
   units=rng.randint(800,1400)
   for defect in defects:
    rate=rng.uniform(0.001,0.012)
    if line=="FS1" and defect=="scratch" and d>150: rate*=4
    if shift=="C": rate*=1.3
    rows.append([day,line,shift,defect,units,round(units*rate)])
with open("data/quality_records.csv","w",newline="") as f:
 import os; os.makedirs("data",exist_ok=True)
 w=csv.writer(open("data/quality_records.csv","w",newline="")); w.writerow(["day","line","shift","defect","units_produced","defects"]); w.writerows(rows)
print(len(rows),"rows")
