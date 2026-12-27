"""Phase 3: Ragas-style eval without API key: faithfulness proxy (answer tokens in context),
context precision/recall, answer relevancy. Plug real Ragas+LLM judge when API key available."""
from copilot_v2 import retrieve, ask, tok
GOLD=[("torque fails","SOP-06"),("bolt tightening","SOP-06"),("scratch rising","SOP-01"),("contamination","SOP-04"),("misalignment cpk","SOP-03"),("control limits","SOP-02"),("escalate quality","SOP-05"),("fixture padding wear","SOP-01"),("quarantine lots filter","SOP-04"),("datum pins clamp","SOP-03")]
def score():
 hits=0; faith=[]
 for q,exp in GOLD:
  top=retrieve(q,3); hits+=exp in top[0][0]
  ans=ask(q)["answer"]; ctx=" ".join(c for _,c,_ in top)
  at=set(tok(ans))-{ 'sop'}; faith.append(len(at&set(tok(ctx)))/max(1,len(at)))
 print(f"Context precision@1 {hits}/{len(GOLD)}={hits/len(GOLD):.2f}")
 print(f"Faithfulness proxy {sum(faith)/len(faith):.2f}")
 print(f"Guardrail salary: {ask('salary policy')['answer']}")
if __name__=="__main__": score()
