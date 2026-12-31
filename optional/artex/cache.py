"""Read-only export of sanitized reports, never a forwarding proxy."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import uuid

ROOT=Path(os.environ.get('REPORTS_ROOT','/reports'))
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path=='/reports':
   data={'reports':[p.parent.name for p in ROOT.glob('*/report.json')][-100:]}
  elif self.path.startswith('/reports/'):
   raw=self.path.removeprefix('/reports/')
   try:rid=str(uuid.UUID(raw))
   except ValueError:self.send_error(404);return
   p=ROOT/rid/'report.json'
   if not p.is_file() or p.stat().st_size>2*1024*1024:self.send_error(404);return
   data=json.loads(p.read_text())
  else:self.send_error(404);return
  b=json.dumps(data,ensure_ascii=False).encode();self.send_response(200)
  self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',8890),Handler).serve_forever()
