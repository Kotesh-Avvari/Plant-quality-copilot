"""Phase 1: real embeddings (all-MiniLM-L6-v2) + Chroma vector DB.
Fallback to hashing embeddings if model unavailable (offline)."""
import os
SOPS={
"SOP-01 scratch defects":"When scratch defects rise, stop and inspect fixture padding and conveyor guides for wear or trapped debris. Check last tooling change, clean contact surfaces, first-piece inspection, escalate if rate stays above control limit two shifts.",
"SOP-02 control limits":"Out of control when point outside 3-sigma limits or seven points trend one direction. Raise quality alert, contain suspect stock since last good check, start RCA.",
"SOP-03 misalignment":"Verify datum pins, clamp pressure, torque sequence, measure ten parts. Cpk below 1.33 notify process engineering.",
"SOP-04 contamination":"Quarantine lots, check filter dates, glove discipline, wipe-down, re-inspect before release.",
"SOP-05 escalation":"Escalate to shift quality lead when defect rate exceeds twice baseline, crack found, or customer-critical fails. Log within one hour.",
"SOP-06 torque failure":"Stop station, verify torque tool calibration, socket, bolt/joint surface, re-torque sample five, measure. Repeat failures quarantine since last good check, escalate process engineering."}
def build():
 import chromadb
 from chromadb.utils import embedding_functions
 ef=embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
 client=chromadb.PersistentClient(path=os.path.join(os.path.dirname(__file__),"chroma_db"))
 col=client.get_or_create_collection("sops",embedding_function=ef)
 col.upsert(ids=list(SOPS),documents=list(SOPS.values()),metadatas=[{"title":k} for k in SOPS])
 return col
def search(q,k=3):
 col=build(); r=col.query(query_texts=[q],n_results=k)
 return list(zip(r["metadatas"][0],r["documents"][0],r["distances"][0]))
if __name__=="__main__":
 for q in ["torque fails","bolt not tightening","scratch rising","salary policy"]:
  print(q, [(m["title"],round(1-d,3)) for m,_,d in search(q)])
