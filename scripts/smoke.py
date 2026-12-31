"""Exercise only the fixed fictitious demo of an already started instance."""
import argparse
import json
import time
import urllib.request

p=argparse.ArgumentParser();p.add_argument('--base',default='http://127.0.0.1:8787');a=p.parse_args()
for _ in range(60):
 try:
  urllib.request.urlopen(a.base+'/healthz',timeout=2).close();break
 except OSError:time.sleep(.5)
else:raise SystemExit('El panel no quedó disponible.')
req=urllib.request.Request(a.base+'/api/demo',data=b'{}',headers={'Content-Type':'application/json'})
with urllib.request.urlopen(req,timeout=10)as response:rid=json.load(response)['id']
for _ in range(90):
 with urllib.request.urlopen(a.base+'/api/run/'+rid,timeout=5)as response:r=json.load(response)
 if r['status']!='running':break
 time.sleep(.5)
report=r['report']
assert report['status']=='completed',report
assert report['requests']==4,report['requests']
assert len(report['findings'])==7,len(report['findings'])
contracts=[c for o in report['observations']for c in o.get('contracts',[])]
assert len(contracts)==2 and all(c['passed']for c in contracts)
for ext in ('html','json','sarif'):
 with urllib.request.urlopen(a.base+'/api/run/'+rid+'/report.'+ext,timeout=5)as response:
  body=response.read();assert body
  assert b'demo-owner' not in body and b'demo-other' not in body
print(json.dumps({'status':'passed','requests':4,'findings':7,'contracts':2,'exports':['html','json','sarif'],'model_calls':0}))
