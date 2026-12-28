"""Stdlib HTTP API + UI. Run: python3 app.py -> http://127.0.0.1:8000"""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from copilot_v2 import ask
from quality_db import build_db
HTML="""<!doctype html><title>Plant Quality Copilot</title><body style='font-family:system-ui;max-width:760px;margin:40px auto;padding:20px'><h1>Plant Quality Copilot</h1><p>Ask numbers (SQL) or procedure (SOP RAG).</p><input id=q style='width:80%;padding:12px' placeholder='What to do when torque fails?'><button onclick=go()>Ask</button><pre id=o style='white-space:pre-wrap;background:#f4f4f4;padding:16px;border-radius:12px'></pre><script>async function go(){let r=await fetch('/ask?q='+encodeURIComponent(q.value));o.textContent=JSON.stringify(await r.json(),null,2)}</script>"""
class H(BaseHTTPRequestHandler):
 def _send(self,code,body,ct):
  self.send_response(code); self.send_header('Content-Type',ct); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
 def do_GET(self):
  from urllib.parse import urlparse,parse_qs
  u=urlparse(self.path)
  if u.path=='/health':
   self._send(200,json.dumps({'status':'ok','service':'plant-quality-copilot'}).encode(),'application/json')
  elif u.path=='/ask':
   q=parse_qs(u.query).get('q',[''])[0].strip()
   if not q: self._send(400,json.dumps({'error':'missing q parameter'}).encode(),'application/json'); return
   if len(q)>500: self._send(400,json.dumps({'error':'q too long (max 500 chars)'}).encode(),'application/json'); return
   # fresh connection per request: sqlite connections are not thread-safe to share
   self._send(200,json.dumps(ask(q,build_db()),default=str).encode(),'application/json')
  elif u.path=='/':
   self._send(200,HTML.encode(),'text/html')
  else:
   self._send(404,json.dumps({'error':'not found','paths':['/','/health','/ask?q=...']}).encode(),'application/json')
 def log_message(self,*a): pass
if __name__=='__main__':
 host=os.getenv('HOST','127.0.0.1'); port=int(os.getenv('PORT','8000'))
 print(f'http://{host}:{port}'); ThreadingHTTPServer((host,port),H).serve_forever()
