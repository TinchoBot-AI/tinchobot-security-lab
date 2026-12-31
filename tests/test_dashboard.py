"""Exercise the shipped dashboard through real loopback HTTP, no browser mocks."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request


class DashboardTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
  with socket.socket() as s:s.bind(('127.0.0.1',0));cls.port=s.getsockname()[1]
  cls.base='http://127.0.0.1:'+str(cls.port)
  cls.proc=subprocess.Popen([sys.executable,'-m','securitylab','--state',str(cls.root/'state'),'--reports',str(cls.root/'reports'),'serve','--port',str(cls.port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env={**os.environ,'TSL_DEMO_URL':'http://127.0.0.1:9'})
  for _ in range(100):
   try:
    urllib.request.urlopen(cls.base+'/healthz',timeout=.3).close();break
   except (OSError,urllib.error.URLError):time.sleep(.05)
  else:cls.proc.terminate();raise RuntimeError('Dashboard failed to start')
  cls.key=(cls.root/'state'/'access-token').read_text()
 @classmethod
 def tearDownClass(cls):cls.proc.terminate();cls.proc.wait(timeout=10);cls.tmp.cleanup()
 def request(self,path,body=None,headers=None):
  h=dict(headers or {})
  if body is not None:h.setdefault('Content-Type','application/json')
  data=json.dumps(body).encode() if body is not None else None
  req=urllib.request.Request(self.base+path,data=data,headers=h)
  try:r=urllib.request.urlopen(req,timeout=5)
  except urllib.error.HTTPError as e:r=e
  with r:return r.status,r.read(),r.headers
 def test_local_ui_and_csp(self):
  status,data,h=self.request('/');self.assertEqual(status,200);self.assertIn(b'TinchoBot',data)
  self.assertIn("script-src 'self'",h['Content-Security-Policy']);self.assertEqual(h['X-Frame-Options'],'DENY')
 def test_private_history_requires_key(self):
  self.assertEqual(self.request('/api/runs')[0],401)
  self.assertEqual(self.request('/api/runs',headers={'Authorization':'Bearer '+self.key})[0],200)
 def test_foreign_host_rejected(self):self.assertEqual(self.request('/',headers={'Host':'foreign.invalid'})[0],400)
 def test_cross_origin_post_rejected(self):self.assertEqual(self.request('/api/demo',{},headers={'Origin':'https://foreign.invalid'})[0],403)
 def test_non_object_and_unknown_route(self):
  self.assertEqual(self.request('/api/demo',[])[0],400)
  self.assertEqual(self.request('/api/unknown',{},headers={'Authorization':'Bearer '+self.key})[0],404)
 def test_missing_authorization_does_not_create_project(self):
  status,_,_=self.request('/api/projects',{'target':'https://example.com','authorized':True})
  self.assertEqual(status,401)
  self.assertEqual(json.loads(self.request('/api/projects',headers={'Authorization':'Bearer '+self.key})[1]),[])
