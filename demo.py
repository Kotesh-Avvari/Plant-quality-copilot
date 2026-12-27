"""EOD demo run: data, PLC, RAG, agent, IQMRS bridge, eval."""
from plc_simulator import ingest
from agent import run
from iqmrs_bridge import handle_incident
from eval_ragas import score
print("=== 1 PLC stream ==="); ingest()
print("\n=== 2 Agent ==="); print(run("Line C scratch rising, what SOP, who escalate?")["answer"])
print("\n=== 3 Torque RAG ==="); print(run("What to do when torque fails?")["answer"])
print("\n=== 4 IQMRS incident ==="); print(handle_incident({"id":"INC-001","line":"FS1","station":"OP12","defect":"scratch"})["copilot_answer"])
print("\n=== 5 Eval ==="); score()
