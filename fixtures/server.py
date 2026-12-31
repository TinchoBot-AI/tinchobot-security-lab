"""Synthetic local application. No database, messages, customer data or AI."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import os


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        path=self.path.split('?',1)[0];secure=path=='/secure'
        if path=='/api/orders/demo-a':
            ok=self.headers.get('Authorization')=='Bearer demo-owner'
            data={'id':'demo-a','item':'Cuaderno ficticio'} if ok else []
            self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(data).encode());return
        if path=='/api/profile':
            self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"iban":"**** 0001"}');return
        self.send_response(200 if path in ('/','/secure','/healthz') else 404)
        self.send_header('Content-Type','text/html; charset=utf-8')
        if secure:
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        body='<h1>Tienda Demo · ficticia</h1><p>Un laboratorio para aprender. No uses datos reales.</p>'
        if not secure:body+='<form method="get"><label>Contraseña ficticia<input type="password"></label></form><a href="/secure">Página con mejores cabeceras</a>'
        self.wfile.write(('<!doctype html><meta charset="utf-8"><title>Tienda Demo</title>'+body).encode())


if __name__=='__main__':ThreadingHTTPServer((os.environ.get('TSL_FIXTURE_HOST','127.0.0.1'),8080),Handler).serve_forever()
