"""Loopback-first dashboard. Bearer auth, strict origins, bounded input."""
import hmac
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import threading
import time
from urllib.parse import urlsplit
import uuid
from . import __version__
from .config import ConfigError,normalize
from .engine import execute
from .store import Store,Busy,access_token


def demo_config():
    target=os.environ.get('TSL_DEMO_URL','')
    if not target:raise ConfigError('La demo no está configurada en esta instalación.')
    host=urlsplit(target).hostname
    return normalize({'name':'Tienda Demo · datos ficticios','target':target,'authorized':True,'paths':['/','/secure'],
      'path_prefixes':['/'],'allow_private_hosts':[host],'crawl':False,'max_requests':12,'max_pages':4,
      'identities':{'owner':'TSL_IDENTITY_DEMO_OWNER','other':'TSL_IDENTITY_DEMO_OTHER'},
      'api_checks':[{'name':'Otro cliente no lee el pedido','path':'/api/orders/demo-a','identity':'other','expect':'deny'},
                    {'name':'Campo de pago enmascarado','path':'/api/profile','identity':'owner','expect':'masked','json_path':'iban'}]})


def serve(host='127.0.0.1',port=8787,state='state',reports='reports'):
    state=Path(state);reports=Path(reports);reports.mkdir(parents=True,exist_ok=True)
    store=Store(state/'state.sqlite3');key=access_token(state)
    static=Path(__file__).with_name('static');allowed=set(os.environ.get('TSL_ALLOWED_HOSTS','localhost,127.0.0.1,::1').split(','))
    demo_runs=set();demo_mutex=threading.Lock();last_demo=[0.0]
    def job(rid,config):
        try:execute(store,rid,config,reports)
        except Exception:
            # Never include response data, request headers or credentials in logs.
            store.finish(rid,{'id':rid,'status':'error','findings':[],'observations':[],'coverage_note':'No se completó el informe. No se repitieron solicitudes automáticamente.'})
    stopped=threading.Event()
    def scheduler():
        while not stopped.wait(30):
            for pid,config,minutes in store.due():
                try:rid=store.start(pid,config)
                except Busy:continue
                store.schedule(pid,minutes)
                threading.Thread(target=job,args=(rid,config),daemon=True).start()
    threading.Thread(target=scheduler,daemon=True).start()
    class Handler(BaseHTTPRequestHandler):
        server_version='TinchoBotSecurityLab'
        def log_message(self,format,*args):pass
        def send(self,status,data,ctype='application/json'):
            body=json.dumps(data,ensure_ascii=False).encode() if ctype=='application/json' else data
            self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers();self.wfile.write(body)
        def valid_host(self):
            raw=self.headers.get('Host','')
            try:hostname=urlsplit('//'+raw).hostname
            except ValueError:return False
            return hostname in allowed
        def authorized(self):
            given=self.headers.get('Authorization','')
            return hmac.compare_digest(given.encode('utf-8'),('Bearer '+key).encode('utf-8'))
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/healthz':self.send(200,{'ok':True,'version':__version__});return
            if not self.valid_host():self.send(400,{'error':'Host no permitido.'});return
            if path=='/api/status':self.send(200,{'version':__version__,'demo_available':bool(os.environ.get('TSL_DEMO_URL')),'authenticated':self.authorized()});return
            if path.startswith('/api/run/'):
                parts=path.split('/');rid=parts[3]
                try:str(uuid.UUID(rid))
                except ValueError:self.send(404,{'error':'No encontrado.'});return
                if not self.authorized() and rid not in demo_runs:self.send(401,{'error':'Se necesita la clave de acceso local.'});return
                try:record=store.run(rid)
                except KeyError:self.send(404,{'error':'No encontrado.'});return
                if len(parts)==5 and parts[4] in ('report.html','report.json','report.sarif'):
                    f=reports/rid/parts[4]
                    if not f.exists():self.send(404,{'error':'El informe aún no está listo.'});return
                    ctype='text/html; charset=utf-8' if f.suffix=='.html' else 'application/octet-stream'
                    self.send(200,f.read_bytes(),ctype);return
                self.send(200,record);return
            if path in ('/api/projects','/api/runs'):
                if not self.authorized():self.send(401,{'error':'Se necesita la clave de acceso local.'});return
                self.send(200,store.projects() if path.endswith('projects') else store.runs());return
            file={'/':'index.html','/app.js':'app.js','/styles.css':'styles.css','/logo.svg':'logo.svg'}.get(path)
            if file:self.send(200,(static/file).read_bytes(),{'html':'text/html; charset=utf-8','js':'application/javascript','css':'text/css','svg':'image/svg+xml'}[file.rsplit('.',1)[1]]);return
            self.send(404,{'error':'No encontrado.'})
        def do_POST(self):
            if not self.valid_host():self.send(400,{'error':'Host no permitido.'});return
            origin=self.headers.get('Origin')
            if origin and origin not in ('http://'+self.headers.get('Host',''),'https://'+self.headers.get('Host','')):
                self.send(403,{'error':'Origen no permitido.'});return
            if self.headers.get('Content-Type','').split(';',1)[0]!='application/json':self.send(415,{'error':'Usá JSON.'});return
            try:size=int(self.headers.get('Content-Length','0'))
            except ValueError:self.send(400,{'error':'Tamaño inválido.'});return
            if not 0<size<=32768:self.send(413,{'error':'Solicitud demasiado grande o vacía.'});return
            try:body=json.loads(self.rfile.read(size))
            except (ValueError,RecursionError):self.send(400,{'error':'JSON inválido.'});return
            if not isinstance(body,dict):self.send(400,{'error':'Se requiere un objeto JSON.'});return
            path=urlsplit(self.path).path
            try:
                if path=='/api/demo':
                    with demo_mutex:
                        if time.time()-last_demo[0]<10:self.send(429,{'error':'Esperá unos segundos antes de repetir la demo.'});return
                        config=demo_config();pid=store.put_project(config);rid=store.start(pid,config)
                        last_demo[0]=time.time();demo_runs.add(rid)
                else:
                    if not self.authorized():self.send(401,{'error':'Se necesita la clave de acceso local.'});return
                    if path=='/api/projects':
                        config=normalize(body);self.send(201,{'id':store.put_project(config)});return
                    if path=='/api/schedule':
                        pid=str(uuid.UUID(body['project_id']));store.project(pid)
                        store.schedule(pid,body['minutes']);self.send(200,{'ok':True});return
                    if path=='/api/run':
                        if not isinstance(body,dict):raise ConfigError('Objeto JSON requerido.')
                        pid=str(uuid.UUID(body['project_id']));config=store.project(pid);rid=store.start(pid,config)
                    else:self.send(404,{'error':'No encontrado.'});return
                threading.Thread(target=job,args=(rid,config),daemon=True).start();self.send(202,{'id':rid})
            except Busy as e:self.send(409,{'error':str(e)})
            except (ConfigError,ValueError,KeyError) as e:self.send(400,{'error':str(e)[:200]})
    server=ThreadingHTTPServer((host,port),Handler);server.daemon_threads=True
    print(f'TinchoBot Security Lab {__version__} · http://{host}:{port}',flush=True)
    print('La clave privada está en el directorio de estado. No se imprime en registros.',flush=True)
    try:server.serve_forever()
    finally:stopped.set();server.server_close()
