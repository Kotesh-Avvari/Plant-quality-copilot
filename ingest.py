"""Real data ingestion: CSV quality records + text/PDF SOPs (pdf via pypdf if installed)."""
import csv,sys
def load_csv(path):
 with open(path) as f: return list(csv.DictReader(f))
def load_sop(path):
 if path.endswith(".pdf"):
  from pypdf import PdfReader; return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
 return open(path).read()
if __name__=="__main__": print(load_sop(sys.argv[1])[:500])
