"""IQMRS <-> Copilot bridge: incident webhook in, SOP+RCA+escalation out."""
from agent import run
def handle_incident(incident):
 q=f"{incident.get('line','')} {incident.get('defect','')} rising, what SOP, who escalate?"
 r=run(q)
 return {"incident_id":incident.get("id"),"line":incident.get("line"),"station":incident.get("station"),"defect":incident.get("defect"),"severity":incident.get("severity","medium"),"steps":r["steps"],"copilot_answer":r["answer"],"action":"Route to line owner, human approves containment"}
if __name__=="__main__":
 import json; print(json.dumps(handle_incident({"id":"INC-001","line":"FS1","station":"OP12","defect":"scratch","severity":"high"}),indent=2))
