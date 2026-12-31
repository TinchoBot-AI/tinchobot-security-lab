"""Opt-in Responses API relay. Reserve worst-case cost first; never retry.

Unknown outcomes keep their reservation AND block further calls. No tools,
targets or provider URLs can be added through this HTTP interface.
"""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import time
import urllib.request
import uuid
from contextlib import contextmanager

class Denied(ValueError):pass
class Ledger:
 def __init__(self,path,cap,inp,out):
  self.path=str(path);self.cap=float(cap);self.inp=float(inp);self.out=float(out)
  with self.db()as d:d.execute('CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY,reserved REAL,status TEXT,at REAL)')
 @contextmanager
 def db(self):
  d=sqlite3.connect(self.path,timeout=10)
  try:
   with d:yield d
  finally:d.close()
 def reserve(self,byte_count,output):
  if not 0<self.cap<=1000 or not self.inp>0 or not self.out>0:raise Denied('IA apagada o tarifas no configuradas.')
  # 1 token / UTF-8 byte is deliberately conservative, plus protocol overhead.
  cost=((byte_count+4096)*self.inp+output*self.out)/1_000_000
  rid=str(uuid.uuid4())
  with self.db()as d:
   d.execute('BEGIN IMMEDIATE')
   if d.execute("SELECT 1 FROM calls WHERE status IN ('reserved','uncertain')").fetchone():raise Denied('Hay un intento pendiente o incierto. No se repetirá.')
   total,count=d.execute('SELECT COALESCE(SUM(reserved),0),COUNT(*) FROM calls').fetchone()
   if total+cost>self.cap or count>=20:raise Denied('Límite total o de 20 llamadas alcanzado.')
   d.execute('INSERT INTO calls VALUES(?,?,?,?)',(rid,cost,'reserved',time.time()))
  return rid
 def finish(self,rid,status):
  with self.db()as d:d.execute("UPDATE calls SET status=? WHERE id=? AND status='reserved'",(status,rid))
def provider(payload,key):
 req=urllib.request.Request('https://api.openai.com/v1/responses',data=payload,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 # No provider-controlled URL, redirects or retry adapter.
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*a,**k):return None
 opener=urllib.request.build_opener(NoRedirect,urllib.request.ProxyHandler({}))
 with opener.open(req,timeout=60)as r:
  raw=r.read(2*1024*1024+1)
  if len(raw)>2*1024*1024:raise Denied('Respuesta demasiado grande.')
  json.loads(raw);return raw
def prepare_request(request,model):
 if not isinstance(request,dict):raise Denied('JSON inválido.')
 # Do not let an agent reference a stored prompt, file, conversation or hosted
 # tool whose expanded input would escape the byte-based budget reservation.
 allowed={'input','instructions','tools','tool_choice','reasoning','text','temperature','top_p','parallel_tool_calls','max_output_tokens'}
 clean={k:v for k,v in request.items()if k in allowed}
 def inspect(value):
  if isinstance(value,dict):
   if any(k in value for k in ('file_id','file_data','file_url','image_url','image_file','conversation','prompt')):raise Denied('Solo texto y funciones locales.')
   if value.get('type') not in (None,'message','input_text','function_call','function_call_output','reasoning'):raise Denied('Tipo de entrada no admitido.')
   # Opaque reasoning may be supplied by the preceding response, never a stored
   # provider-side item reference. Its encrypted text is included in the budget.
   if value.get('type')=='reasoning':value.pop('id',None)
   for child in value.values():inspect(child)
  elif isinstance(value,list):
   for child in value:inspect(child)
 inspect(clean.get('input'))
 if not isinstance(clean.get('input'),(str,list)):raise Denied('Entrada de texto requerida.')
 tools=clean.get('tools',[])
 if not isinstance(tools,list) or any(not isinstance(t,dict) or t.get('type')!='function'for t in tools):raise Denied('Solo esquemas de funciones locales.')
 clean['model']=model;clean['stream']=False;clean['store']=False
 clean['max_output_tokens']=min(1500,max(16,int(clean.get('max_output_tokens',1500))))
 payload=json.dumps(clean).encode()
 if len(payload)>65536:raise Denied('Entrada fuera del límite.')
 return payload,clean['max_output_tokens']
def serve():
 state=Path('/data/state');state.mkdir(parents=True,exist_ok=True)
 ledger=Ledger(state/'ai-budget.sqlite3',os.environ.get('AR_BUDGET_USD','0'),os.environ.get('AR_INPUT_PER_MILLION','0'),os.environ.get('AR_OUTPUT_PER_MILLION','0'))
 key=os.environ.get('AR_PROVIDER_KEY','').strip()
 model=os.environ.get('AR_MODEL','')
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   rid=None
   try:
    if self.path!='/v1/responses' or not key or not model:raise Denied('Modelo no habilitado.')
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=65536:raise Denied('Entrada fuera del límite.')
    request=json.loads(self.rfile.read(n))
    payload,output=prepare_request(request,model)
    rid=ledger.reserve(len(payload),output)
    raw=provider(payload,key);ledger.finish(rid,'completed')
    self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
   except Exception:
    if rid:ledger.finish(rid,'uncertain')
    b=b'{"error":{"message":"IA bloqueada, limite alcanzado o intento incierto; no se reintenta."}}'
    self.send_response(409);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 ThreadingHTTPServer(('0.0.0.0',8891),Handler).serve_forever()
if __name__=='__main__':serve()
