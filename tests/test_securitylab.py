import contextlib
import io
import json
import os
from pathlib import Path
import socket
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from securitylab.config import normalize,ConfigError,address_allowed,in_scope,path_ok
from securitylab.net import fetch,resolve,ScopeError
from securitylab.store import Store,Busy,Exhausted,access_token
from securitylab.engine import execute
from securitylab.report import render,sarif


def config(**extra):return normalize({'target':'https://example.com/','authorized':True,**extra})


class ConfigTests(unittest.TestCase):
 def test_authorization_required(self):
  with self.assertRaises(ConfigError):normalize({'target':'https://example.com'})
 def test_protocol_and_credential_rejection(self):
  for url in ('file:///etc/passwd','http://user:pass@example.com/','https://example.com/?token=x','https://example.com/#token','https://example.com\\@127.0.0.1/'):
   with self.subTest(url=url),self.assertRaises(ConfigError):normalize({'target':url,'authorized':True})
 def test_path_escape_rejected(self):
  for p in ('//other.example/','/../admin','/%252e%252e/admin','/a%0db','/a\\b','https://other.example/','/delete/1','/logout'):
   self.assertFalse(path_ok(p),p)
 def test_prefix_is_path_segment(self):
  c=config(paths=['/app/'],path_prefixes=['/app/'])
  self.assertTrue(in_scope(c,'/app/home'));self.assertFalse(in_scope(c,'/application'))
 def test_limits_are_bounded(self):
  for name,value in [('max_requests',101),('max_pages',100),('max_seconds',301),('timeout_seconds',99)]:
   with self.assertRaises(ConfigError):config(**{name:value})
 def test_private_grant_exact_only(self):
  for allowed in (['10.0.0.0/8'],['*'],['different.example']):
   with self.assertRaises(ConfigError):config(allow_private_hosts=allowed)
 def test_private_and_metadata(self):
  c=config(allow_private_hosts=['example.com'])
  self.assertTrue(address_allowed('127.0.0.1','example.com',c));self.assertTrue(address_allowed('::1','example.com',c))
  self.assertFalse(address_allowed('10.0.0.1','different.example',c))
  for ip in ('169.254.169.254','fd00:ec2::254','0.0.0.0','224.0.0.1','::ffff:169.254.169.254'):
   self.assertFalse(address_allowed(ip,'example.com',c),ip)
 def test_identity_secrets_must_be_named(self):
  for v in ('MY_TOKEN','AWS_SECRET_ACCESS_KEY','the-actual-token'):
   with self.assertRaises(ConfigError):config(identities={'owner':v})
 def test_api_contract_rejects_write_method(self):
  # A method cannot enable writes: the engine only implements GET. Unknown
  # method configuration is rejected rather than silently promising a write test.
  with self.assertRaises(ConfigError):config(api_checks=[{'path':'/api/item','method':'DELETE'}])
 def test_mixed_dns_response_blocked(self):
  entries=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('8.8.8.8',443)),(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',443))]
  with patch('socket.getaddrinfo',return_value=entries),self.assertRaises(ScopeError):resolve(config())


class StoreTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'state.db';self.s=Store(self.path)
 def test_request_budget_survives_reopen(self):
  c=config(max_requests=1);pid=self.s.put_project(c);rid=self.s.start(pid,c);self.s.reserve(rid,'/','anonymous')
  with self.assertRaises(Exhausted):Store(self.path).reserve(rid,'/','anonymous')
 def test_no_overlapping_scans(self):
  c=config();pid=self.s.put_project(c);self.s.start(pid,c)
  with self.assertRaises(Busy):self.s.start(pid,c)
 def test_query_not_in_receipt(self):
  c=config();rid=self.s.start(self.s.put_project(c),c);self.s.reserve(rid,'/api?private=SECRET','anonymous')
  with self.s.db() as d:self.assertEqual(d.execute('SELECT path FROM receipts').fetchone()[0],'/api')
 def test_access_key_persistent_and_private(self):
  self.assertEqual(access_token(self.tmp.name),access_token(self.tmp.name))
  if os.name!='nt':self.assertEqual((Path(self.tmp.name)/'access-token').stat().st_mode&0o777,0o600)
 def test_schedule_opt_in_and_limits(self):
  pid=self.s.put_project(config());self.assertEqual(self.s.projects()[0]['schedule_minutes'],0);self.assertEqual(self.s.due(),[])
  with self.assertRaises(ValueError):self.s.schedule(pid,1)
  self.s.schedule(pid,1440);self.assertEqual(self.s.projects()[0]['schedule_minutes'],1440)
  self.s.schedule(pid,0);self.assertEqual(self.s.due(),[])


class Fixture(BaseHTTPRequestHandler):
 requests=[]
 def log_message(self,*a):pass
 def do_GET(self):
  self.requests.append((self.path,self.headers.get('Authorization')))
  if self.path=='/redirect':self.send_response(302);self.send_header('Location','http://169.254.169.254/');self.end_headers();return
  if self.path=='/slow':
   self.send_response(200);self.send_header('Content-Type','text/plain');self.end_headers()
   for _ in range(10):
    try:self.wfile.write(b'.');self.wfile.flush();time.sleep(.2)
    except (BrokenPipeError,ConnectionResetError):break
   return
  if self.path=='/api/item':
   data={'id':'fixture-a','private':'DO-NOT-SAVE-THIS'} if self.headers.get('Authorization')=='Bearer owner-token' else []
   self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(data).encode());return
  self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Set-Cookie','session=DO-NOT-SAVE-COOKIE');self.end_headers();self.wfile.write(b'<form method="get"><input type="password"></form><a href="https://third-party.invalid/">Third</a>')


class IntegrationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.http=ThreadingHTTPServer(('127.0.0.1',0),Fixture);cls.thread=threading.Thread(target=cls.http.serve_forever,daemon=True);cls.thread.start()
 @classmethod
 def tearDownClass(cls):cls.http.shutdown();cls.http.server_close()
 def setUp(self):
  Fixture.requests=[];self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.s=Store(Path(self.tmp.name)/'state.db');self.reports=Path(self.tmp.name)/'reports'
 def cfg(self,**kwargs):return config(target='http://127.0.0.1:'+str(self.http.server_port)+'/',allow_private_hosts=['127.0.0.1'],**kwargs)
 def run_scan(self,c):return execute(self.s,self.s.start(self.s.put_project(c),c),c,self.reports)
 def test_real_fixture_report_and_no_secrets(self):
  r=self.run_scan(self.cfg());self.assertEqual(r['status'],'completed');self.assertEqual(len(Fixture.requests),1)
  self.assertTrue(any(f['rule']=='FORM-PASSWORD-GET'for f in r['findings']))
  data=''.join(p.read_text()for p in (self.reports/r['id']).iterdir())
  self.assertNotIn('DO-NOT-SAVE-COOKIE',data);self.assertNotIn('DO-NOT-SAVE-THIS',data)
 def test_redirect_is_never_followed(self):
  r=fetch(self.cfg(paths=['/redirect']),'/redirect');self.assertEqual(r['status'],302);self.assertEqual(len(Fixture.requests),1)
 def test_slow_stream_has_wall_deadline(self):
  c=self.cfg();c['timeout_seconds']=.5;now=time.monotonic()
  with self.assertRaises((TimeoutError,socket.timeout)):fetch(c,'/slow')
  self.assertLess(time.monotonic()-now,1.5)
 def test_http_failure_not_retried(self):
  with patch('securitylab.net.fetch',side_effect=TimeoutError)as request:
   r=self.run_scan(self.cfg());self.assertEqual(request.call_count,1)
  self.assertEqual(r['status'],'partial');self.assertEqual(r['requests'],1)
 def test_identity_cache_separated_and_denials_supported(self):
  c=self.cfg(identities={'owner':'TSL_IDENTITY_TEST_OWNER','other':'TSL_IDENTITY_TEST_OTHER'},api_checks=[
   {'name':'Owner reads','path':'/api/item','identity':'owner','expect':'ok'},
   {'name':'Other denied','path':'/api/item','identity':'other','expect':'deny'},
   {'name':'Other denied again','path':'/api/item','identity':'other','expect':'deny'}])
  with patch.dict(os.environ,{'TSL_IDENTITY_TEST_OWNER':'owner-token','TSL_IDENTITY_TEST_OTHER':'other-token'}):r=self.run_scan(c)
  self.assertEqual(r['requests'],3);self.assertEqual(len(Fixture.requests),3)
  api_observations=[x for x in r['observations']if x['path']=='/api/item']
  self.assertEqual(sum(len(x['contracts'])for x in api_observations),3)
  self.assertTrue(all(c['passed']for x in api_observations for c in x['contracts']))
  self.assertNotIn('DO-NOT-SAVE-THIS',json.dumps(r));self.assertNotIn('owner-token',json.dumps(r))
 def test_missing_identity_is_coverage_gap(self):
  c=self.cfg(identities={'missing':'TSL_IDENTITY_UNSET_FOR_TEST'},api_checks=[{'path':'/api/item','identity':'missing','expect':'ok'}])
  with patch.dict(os.environ,{},clear=True):r=self.run_scan(c)
  self.assertEqual(r['status'],'partial');self.assertTrue(any(x['state']=='missing_identity'for x in r['observations']))
 def test_page_budget_reports_unchecked(self):
  r=self.run_scan(self.cfg(paths=['/','/second'],max_pages=1));self.assertEqual(r['status'],'partial');self.assertIn('/second',r['unchecked'])
 def test_request_budget_not_reset(self):
  r=self.run_scan(self.cfg(paths=['/','/second'],max_requests=1));self.assertEqual(r['status'],'partial');self.assertEqual(r['requests'],1)
 def test_report_escapes_all_target_text(self):
  r=self.run_scan(self.cfg(name='<img src=x onerror=alert(1)>'));html=render(r)
  self.assertNotIn('<img src=x',html);self.assertIn('&lt;img',html);self.assertNotIn('<script',html)
  self.assertEqual(sarif(r)['version'],'2.1.0')


if __name__=='__main__':unittest.main()
