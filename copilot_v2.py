"""Plant Quality Copilot v2: hybrid RAG (BM25+dense hashing embeddings),
reranking, guardrail, citations, eval. Synthetic SOPs incl SOP-06 torque
(generic synthetic, replace with real ZF procedure). No API key needed;
LLM generation is extractive fallback, plug LLM via generate() hook."""
import math, re, hashlib
import numpy as np
from collections import Counter
import sys; sys.path.insert(0,'/home/hatch/workspace/proactivity/plant-quality-copilot')
from copilot import SOPS, build_db, answer as sql_answer, parse_intent
SOPS=dict(SOPS)
SOPS["SOP-06 torque failure"]="When torque fails, stop the station, verify torque tool calibration and socket condition, check bolt and joint surface, re-torque a sample of five parts and measure. If failures repeat, quarantine parts since last good check and escalate to process engineering and shift quality lead."
# chunking: by sentence groups ~40 words
def chunk(text,n=40):
 w=text.split(); return [' '.join(w[i:i+n]) for i in range(0,len(w),max(1,n-10))]
CHUNKS=[(t,c) for t,txt in SOPS.items() for c in chunk(txt)]
def tok(s): return re.findall(r"[a-z]+",s.lower())
# dense: hashing embedding 256d with synonym expansion
SYN={"bolt":"torque","tightening":"torque","tighten":"torque","fails":"failure","failed":"failure","rising":"rise","increase":"rise"}
def embed(s):
 v=np.zeros(256)
 for w in tok(s):
  for x in [w,SYN.get(w,w)]:
   h=int(hashlib.md5(x.encode()).hexdigest(),16); v[h%256]+=1
 return v/(np.linalg.norm(v) or 1)
EMB=np.array([embed(c) for _,c in CHUNKS])
# BM25
DF=Counter(); [DF.update(set(tok(c))) for _,c in CHUNKS]
def bm25(q,c):
 score=0; tf=Counter(tok(c)); N=len(CHUNKS)
 for w in tok(q):
  if w in tf: score+=math.log((N-DF[w]+.5)/(DF[w]+.5)+1)*tf[w]*2.2/(tf[w]+1.2)
 return score
def retrieve(q,k=3):
 qv=embed(q); dense=EMB@qv
 bm=np.array([bm25(q,c) for _,c in CHUNKS]); bm=bm/(bm.max() or 1)
 hybrid=0.6*dense+0.4*bm
 idx=np.argsort(-hybrid)[:k*2]
 # rerank: exact keyword overlap bonus
 rerank=sorted(idx,key=lambda i:-(hybrid[i]+0.1*len(set(tok(q))&set(tok(CHUNKS[i][1])))/max(1,len(set(tok(q))))))
 return [(CHUNKS[i][0],CHUNKS[i][1],float(hybrid[i])) for i in rerank[:k]]
def ask(q,con=None):
 intent,_=parse_intent(q)
 if any(w in q.lower() for w in ["torque","bolt","tighten","policy","salary"]): intent="sop"
 if intent!="sop" and con is not None:
  i,sql,ans=sql_answer(con,q); return {"route":"sql","intent":i,"sql":sql,"answer":ans}
 hits=retrieve(q)
 if not hits or hits[0][2]<0.15 or not ((set(tok(q))-{ 'what','is','the','to','do','when','how'}) & set(tok(hits[0][1]))):
  return {"route":"rag","answer":"Not in SOPs. Escalate to shift quality lead.","hits":hits}
 title,txt,score=hits[0]
 return {"route":"rag","answer":f"{txt} [{title}]","hits":hits}
EVAL=[("What to do when torque fails?","SOP-06"),("Bolt not tightening, what check?","SOP-06"),("Scratch defects rising procedure","SOP-01"),("When escalate quality issue?","SOP-05"),("Contamination response","SOP-04"),("Misalignment Cpk below 1.33","SOP-03"),("Control limits out of control","SOP-02"),("What is salary policy?","GUARDRAIL")]
def run_eval():
 correct=0
 for q,exp in EVAL:
  r=ask(q); top=r["hits"][0][0] if r.get("hits") else ""
  ok=(exp in top) or (exp=="GUARDRAIL" and "Not in SOPs" in r["answer"])
  correct+=ok; print(q,"->",top,round(r["hits"][0][2],2) if r.get("hits") else "", "OK" if ok else "MISS")
 print(f"Retrieval accuracy {correct}/{len(EVAL)}={100*correct/len(EVAL):.0f}%")
if __name__=="__main__":
 con=build_db()
 for q in ["What to do when torque fails?","Bolt not tightening?","Which line had most defects this week?","What is salary policy?"]:
  print("\nQ:",q); print(ask(q,con))
 run_eval()
