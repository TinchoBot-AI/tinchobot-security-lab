"""DNS-pinned HTTP client. No proxies, redirects, TLS bypasses or retries."""
import hashlib
import http.client
import ipaddress
import socket
import ssl
import io
import queue
import threading
import time
from urllib.parse import urlsplit
from .config import MAX_BODY, address_allowed, in_scope


class ScopeError(ValueError):pass


class DeadlineReader(io.RawIOBase):
    def __init__(self,sock,deadline):
        super().__init__();self.sock=sock;self.deadline=deadline
        # Keep the socket's IO reference alive when HTTPConnection closes a
        # Connection: close response immediately after reading its headers.
        self.reader=sock.makefile('rb',buffering=0)
    def readable(self):return True
    def readinto(self,buffer):
        left=self.deadline-time.monotonic()
        if left<=0:raise TimeoutError('Request deadline reached')
        self.sock.settimeout(left)
        return self.reader.readinto(buffer)
    def close(self):
        if not self.closed:self.reader.close()
        super().close()


class DeadlineSocket:
    def __init__(self,sock,deadline):self.sock=sock;self.deadline=deadline
    def makefile(self,*args,**kwargs):return io.BufferedReader(DeadlineReader(self.sock,self.deadline))
    def __getattr__(self,name):return getattr(self.sock,name)


class PinnedHTTP(http.client.HTTPConnection):
    def __init__(self,host,port,ip,timeout):
        super().__init__(host,port,timeout=timeout);self.ip=ip
    def connect(self):self.sock=socket.create_connection((self.ip,self.port),self.timeout)


class PinnedHTTPS(PinnedHTTP):
    def connect(self):
        raw=socket.create_connection((self.ip,self.port),self.timeout)
        try:self.sock=ssl.create_default_context().wrap_socket(raw,server_hostname=self.host)
        except BaseException:raw.close();raise


def resolve(config):
    result=queue.Queue(maxsize=1)
    def lookup():
        try:result.put((True,socket.getaddrinfo(config['host'],config['port'],type=socket.SOCK_STREAM)))
        except Exception as e:result.put((False,e))
    threading.Thread(target=lookup,daemon=True).start()
    try:ok,value=result.get(timeout=min(5,config['timeout_seconds']))
    except queue.Empty:raise TimeoutError('DNS deadline reached')
    if not ok:raise value
    addresses=list(dict.fromkeys(r[4][0] for r in value))
    if not addresses or any(not address_allowed(ip,config['host'],config) for ip in addresses):
        raise ScopeError('El destino resuelve a una dirección fuera del alcance permitido.')
    return addresses


def fetch(config,path,*,token=None):
    deadline=time.monotonic()+config['timeout_seconds']
    if not in_scope(config,path):raise ScopeError('Ruta fuera del alcance.')
    ips=resolve(config)
    cls=PinnedHTTPS if config['scheme']=='https' else PinnedHTTP
    connection=cls(config['host'],config['port'],ips[0],config['timeout_seconds'])
    headers={'User-Agent':'TinchoBot-Security-Lab/0.1 (authorized-readonly)','Accept':'text/html, application/json;q=0.9','Accept-Encoding':'identity','Connection':'close'}
    if token:
        if any(c in token for c in '\r\n') or len(token)>16384:raise ScopeError('Credencial de prueba inválida.')
        headers['Authorization']='Bearer '+token
    try:
        connection.request('GET',path,headers=headers)
        connection.sock=DeadlineSocket(connection.sock,deadline)
        r=connection.getresponse();raw=r.read(MAX_BODY+1)
        return {'status':r.status,'headers':r.getheaders(),'body':raw[:MAX_BODY],'truncated':len(raw)>MAX_BODY,
                'body_sha256':hashlib.sha256(raw[:MAX_BODY]).hexdigest()}
    finally:connection.close()
