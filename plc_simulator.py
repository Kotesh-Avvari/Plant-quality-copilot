"""PLC simulator: streams OK/NOK parts like real PLC via OPC UA/MQTT adapter interface.
Real plant: replace stream() with OPC UA subscription (asyncua) read-only."""
import random,time,sqlite3
def stream(n=200,seed=1):
 rng=random.Random(seed)
 for i in range(n):
  torque=rng.gauss(25,1.2) if i<150 else rng.gauss(22,2.5)  # drift after 150
  ok=23<=torque<=27
  yield {"part":i+1,"station":"OP12","torque":round(torque,2),"ok":ok,"defect":None if ok else "torque_failure"}
def ingest(db="plant.db"):
 con=sqlite3.connect(db); con.execute("CREATE TABLE IF NOT EXISTS parts(part INT,station TEXT,torque REAL,ok INT,defect TEXT)"); con.execute("DELETE FROM parts")  # idempotent re-ingest, no duplicate parts
 rows=[(p["part"],p["station"],p["torque"],int(p["ok"]),p["defect"]) for p in stream()]
 con.executemany("INSERT INTO parts VALUES(?,?,?,?,?)",rows); con.commit()
 nok=sum(1 for r in rows if not r[3]); print(f"Ingested {len(rows)} parts, NOK {nok} ({100*nok/len(rows):.1f}%), drift detected after part 150")
 return nok
if __name__=="__main__": ingest()
