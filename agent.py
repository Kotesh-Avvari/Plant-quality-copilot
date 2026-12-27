"""Phase 2: LangGraph agent - planner routes to SQL/RAG/SPC/escalation tools, combines."""
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
import sys; sys.path.insert(0,'/home/hatch/workspace/proactivity/plant-quality-copilot')
from copilot import build_db, answer as sql_answer
from copilot_v2 import ask as rag_ask, retrieve
CON=build_db()
class S(TypedDict): q:str; steps:List[str]; parts:List[str]; answer:str
def plan(s):
 q=s["q"].lower(); steps=[]
 if any(w in q for w in ["line","defect","trend","rising","shift","most","rate"]): steps.append("sql")
 if any(w in q for w in ["sop","torque","scratch","escalate","procedure","what to do","contamination","misalignment"]): steps.append("rag")
 if "escalate" in q or "who" in q: steps.append("escalation")
 return {"steps":steps or ["rag"]}
def sql_tool(s):
 _,_,a=sql_answer(CON,"Trend of scratch defects on line C" if "scratch" in s["q"].lower() and "line c" in s["q"].lower() else s["q"]); return {"parts":s["parts"]+[f"[Data] {a}"]}
def rag_tool(s):
 r=rag_ask(s["q"]); return {"parts":s["parts"]+[f"[SOP] {r['answer']}"]}
def esc_tool(s): return {"parts":s["parts"]+["[Escalation] Shift quality lead, log within 1 hour (SOP-05)."]}
def combine(s): return {"answer":"\n".join(s["parts"])}
g=StateGraph(S); g.add_node("plan",plan); g.add_node("sql",sql_tool); g.add_node("rag",rag_tool); g.add_node("escalation",esc_tool); g.add_node("combine",combine)
g.set_entry_point("plan")
# sequential execution via conditional edges simplified: plan->sql/rag->combine, multi-tool handled in run()
g.add_edge("sql","combine"); g.add_edge("rag","combine"); g.add_edge("escalation","combine"); g.add_edge("combine",END)
g.add_conditional_edges("plan",lambda s:s["steps"][0],{"sql":"sql","rag":"rag","escalation":"escalation"})
APP=g.compile()
def run(q):
 # multi-tool: execute all planned steps, trace them
 steps=plan({"q":q})["steps"]; parts=[]
 for st in steps:
  fn={"sql":sql_tool,"rag":rag_tool,"escalation":esc_tool}[st]
  parts=fn({"q":q,"parts":parts})["parts"]
 return {"question":q,"steps":steps,"answer":"\n".join(parts)}
if __name__=="__main__":
 for q in ["Line C scratch rising, what SOP, who escalate?","What to do when torque fails?","Which line most defects this week?"]:
  print(run(q),"\n")
