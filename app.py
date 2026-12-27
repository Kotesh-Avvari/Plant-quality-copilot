"""Stdlib HTTP API + UI. Run: python3 app.py -> http://127.0.0.1:8000"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from copilot_v2 import ask
import sys; sys.path.insert(0,'/home/hatch/workspace/proactivity/plant-quality-copilot')
from copilot import build_db
CON=build_db()
HTML="""<!doctype html><title>Plant Quality Copilot</title><body style='font-family:system-ui;max-width:760px;margin:40px auto;padding:20px'><h1>Plant Quality Copilot</h1><p>Ask numbers (SQL) or procedure (SOP RAG).</p><input id=q style='width:80%;padding:12px' placeholder='What to do when torque fails?'><button onclick=go()>Ask</button><pre id=o style='white-space:pre-wrap;background:#f4f4f4;padding:16px;border-radius:12px'></pre><script>async function go(){let r=await fetch('/ask?q='+encodeURIComponent(q.value));o.textContent=JSON.stringify(await r.json(),null,2)}</script>"""
class H(BaseHTTPRequestHandler):
 def do_GET(self):
  from urllib.parse import urlparse,parse_qs
  u=urlparse(self.path)
  if u.path=='/ask':
   q=parse_qs(u.query).get('q',[''])[0]; body=json.dumps(ask(q,CON),default=str).encode(); ct='application/json'
  else: body=HTML.encode(); ct='text/html'
  self.send_response(200); self.send_header('Content-Type',ct); self.end_headers(); self.wfile.write(body)
 def log_message(self,*a): pass
if __name__=='__main__': print('http://127.0.0.1:8000'); HTTPServer(('127.0.0.1',8000),H).serve_forever()
