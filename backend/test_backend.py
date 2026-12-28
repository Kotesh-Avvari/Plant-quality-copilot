"""Run: .venv/bin/python -m pytest backend/test_backend.py  (or plain python)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("SMTP_HOST", None)
os.environ["API_KEY"]="test-key"  # must never fake-send in tests

try:
    from fastapi.testclient import TestClient
except ModuleNotFoundError:
    raise SystemExit("backend tests need backend deps: pip install -r backend/requirements.txt")
from backend.main import app, resolve_recipients, tree_text, FailureTree, TreeBranch

c = TestClient(app, raise_server_exceptions=False)

def test_health_and_routing():
    assert c.get("/health").json()["org_rows"] >= 16
    r = c.get("/routing", params={"line": "FS1", "step": "detected"}).json()
    assert r["next_step"] == "acknowledge" and r["responsible_role"] == "line_owner"
    assert r["recipients"] == ["avvari.kotesh@ranegroup.com", "k.bharath-contr@ranegroup.com"]
    r = c.get("/routing", params={"line": "FS1", "step": "containment"}).json()
    assert r["responsible_role"] == "quality_engineer"

def test_tree_text():
    t = FailureTree(title="T", branches=[TreeBranch(name="Fixture", causes=["Padding worn"], check_first=True)],
                    reading="Check padding first.")
    s = tree_text(t)
    assert "★" in s and "Padding worn" in s and "Reading the tree" in s

def test_no_smtp_no_fake_send():
    assert c.post("/alerts/escalation", json={"incident_id":"INC-001","line":"FS1"}).status_code==401
    r = c.post("/alerts/escalation", headers={"X-API-Key":"test-key"}, json={"incident_id": "INC-001", "line": "FS1"})
    assert r.status_code == 503 and "SMTP not configured" in r.text

if __name__ == "__main__":
    test_health_and_routing(); test_tree_text(); test_no_smtp_no_fake_send()
    print("backend tests OK")
