"""Real data ingestion: CSV quality records + text/PDF SOPs (pdf via pypdf if installed).

CSV schema: day,line,shift,defect,units_produced,defects
Rows are validated: required columns present, units/defects whole numbers,
0 <= defects <= units_produced. Bad rows raise ValueError naming the row.
"""
import csv, sys

REQUIRED = ["day", "line", "shift", "defect", "units_produced", "defects"]

def load_csv(path):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}; expected {REQUIRED}")
        rows = []
        for i, row in enumerate(reader, start=2):
            try:
                units = int(row["units_produced"]); defects = int(row["defects"])
            except (TypeError, ValueError):
                raise ValueError(f"{path} row {i}: units_produced/defects must be whole numbers, got {row['units_produced']!r}/{row['defects']!r}")
            if units < 0 or defects < 0 or defects > units:
                raise ValueError(f"{path} row {i}: need 0 <= defects ({defects}) <= units_produced ({units})")
            if not all((row[c] or "").strip() for c in ("day", "line", "shift", "defect")):
                raise ValueError(f"{path} row {i}: day/line/shift/defect must not be empty")
            rows.append(row)
        return rows

def load_sop(path):
    if path.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ModuleNotFoundError:
            raise SystemExit("PDF SOPs need pypdf: pip install pypdf (or supply .txt)")
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    with open(path) as f:
        return f.read()

def run(arg):
    if arg.lower().endswith(".csv"):
        rows = load_csv(arg)
        print(f"{arg}: {len(rows)} valid rows, {sum(int(r['defects']) for r in rows)} defects, "
              f"{len({r['day'] for r in rows})} days, lines {sorted({r['line'] for r in rows})}")
    else:
        print(load_sop(arg)[:500])

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 ingest.py <sop.txt|sop.pdf|records.csv>")
    arg = sys.argv[1]
    try:
        run(arg)
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"ingest error: {e}")

