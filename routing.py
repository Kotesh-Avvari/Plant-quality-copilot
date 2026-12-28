"""Auto-routing: abnormality -> line owner + shift quality lead, from config/org_chart.csv.

Single source of truth is the org chart CSV (same file the backend uses).
Current chart (2026-12-27): every role on every line routes to
Kotesh Avvari <avvari.kotesh@ranegroup.com> and Bharath K <k.bharath-contr@ranegroup.com>.
Replace the CSV rows when the full org chart is supplied — no code change needed.
"""
import csv, math, os, sys

CHART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "org_chart.csv")

def _rows(path=CHART):
    with open(path, newline="") as f:
        return [r for r in csv.DictReader(f) if (r.get("active") or "true").strip().lower() == "true"]

def lines(path=CHART):
    return sorted({r["line"] for r in _rows(path)})

def recipients(line, rate, limit=2.0, path=CHART):
    """Emails to alert when `line` reject rate (%) crosses `limit`; [] if in control."""
    if not isinstance(rate, (int, float)) or math.isnan(rate) or rate < 0:
        raise ValueError(f"rate must be a non-negative number, got {rate!r}")
    rows = _rows(path)
    known = sorted({r["line"] for r in rows})
    if line not in known:
        raise ValueError(f"unknown line {line!r}; org chart has {known}")
    if rate <= limit:
        return []
    seen, out = set(), []
    for role in ("line_owner", "shift_quality_lead"):
        for r in rows:
            if r["line"] == line and r["role"] == role and r["email"] not in seen:
                seen.add(r["email"]); out.append(r["email"])
    return out

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 routing.py <LINE> <rate%>  e.g. python3 routing.py FS1 2.81")
    try:
        print(recipients(sys.argv[1], float(sys.argv[2])) or "in control — no alert")
    except ValueError as e:
        raise SystemExit(f"routing error: {e}")
