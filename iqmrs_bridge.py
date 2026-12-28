"""IQMRS <-> Copilot bridge: incident webhook in, SOP+RCA+escalation out.

Human approves containment — the bridge only drafts routing and the SOP answer.
If the incident carries `rate` (% rejects) and `limit`, alert recipients are
resolved from config/org_chart.csv via routing.recipients().
"""
from agent import run
from routing import recipients

REQUIRED = ("id", "line", "defect")
SEVERITIES = {"low", "medium", "high", "critical"}

def handle_incident(incident):
    if not isinstance(incident, dict):
        raise ValueError(f"incident must be a dict, got {type(incident).__name__}")
    missing = [k for k in REQUIRED if not str(incident.get(k) or "").strip()]
    if missing:
        raise ValueError(f"incident missing required fields {missing}")
    severity = str(incident.get("severity", "medium")).strip().lower()
    if severity not in SEVERITIES:
        raise ValueError(f"severity must be one of {sorted(SEVERITIES)}, got {severity!r}")
    q = f"{incident['line']} {incident['defect']} rising, what SOP, who escalate?"
    r = run(q)
    out = {"incident_id": incident["id"], "line": incident["line"],
           "station": incident.get("station"), "defect": incident["defect"],
           "severity": severity, "steps": r["steps"], "copilot_answer": r["answer"],
           "action": "Route to line owner, human approves containment"}
    if incident.get("rate") is not None:
        out["recipients"] = recipients(incident["line"], float(incident["rate"]),
                                        float(incident.get("limit", 2.0)))
    return out

if __name__ == "__main__":
    import json
    print(json.dumps(handle_incident({"id": "INC-001", "line": "FS1", "station": "OP12",
                                      "defect": "scratch", "severity": "high", "rate": 2.81}), indent=2))
