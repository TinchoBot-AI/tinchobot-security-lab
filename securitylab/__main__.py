import argparse
import json
import os
from pathlib import Path
import sys
from .config import ConfigError,normalize
from .engine import execute
from .store import Store,Busy,access_token


def main():
    p=argparse.ArgumentParser(prog='securitylab',description='Verificación web/API autorizada, acotada y de solo lectura.')
    p.add_argument('--state',default=os.environ.get('TSL_STATE','state'));p.add_argument('--reports',default=os.environ.get('TSL_REPORTS','reports'))
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('serve');s.add_argument('--host',default='127.0.0.1');s.add_argument('--port',type=int,default=8787)
    scan=sub.add_parser('scan');scan.add_argument('--config',required=True);scan.add_argument('--fail-on',choices=('high','medium','low'),default=None)
    sub.add_parser('token');sub.add_parser('doctor')
    init=sub.add_parser('init');init.add_argument('--target',required=True);init.add_argument('--output',default='my-site.json');init.add_argument('--authorized',action='store_true')
    a=p.parse_args()
    try:
        if a.command=='token':print(access_token(a.state));return 0
        if a.command=='doctor':
            print(json.dumps({'python':sys.version.split()[0],'state_writable':os.access(Path(a.state).parent,os.W_OK),'model_required':False,'target_requests':0,'note':'No comprueba ni modifica hosts, Kubernetes ni servicios externos.'}));return 0
        if a.command=='init':
            config={'name':'Mi aplicación','target':a.target,'authorized':a.authorized,'paths':['/'],'path_prefixes':['/'],'crawl':False,'max_requests':30,'max_pages':12,'timeout_seconds':8,'max_seconds':120}
            normalize(config)
            with open(a.output,'x',encoding='utf-8')as f:json.dump(config,f,ensure_ascii=False,indent=2)
            print('Configuración creada: '+a.output);return 0
        if a.command=='serve':
            from .server import serve
            serve(a.host,a.port,a.state,a.reports);return 0
        config=normalize(json.loads(Path(a.config).read_text(encoding='utf-8')))
        store=Store(Path(a.state)/'state.sqlite3');pid=store.put_project(config);rid=store.start(pid,config)
        report=execute(store,rid,config,a.reports)
        print(json.dumps({'id':rid,'status':report['status'],'requests':report['requests'],'findings':len(report['findings']),'report':str(Path(a.reports)/rid/'report.html'),'model_cost_usd':0},ensure_ascii=False))
        if report['status']!='completed':return 1
        rank={'low':1,'medium':2,'high':3}
        return 2 if a.fail_on and any(rank[f['severity']]>=rank[a.fail_on] for f in report['findings']) else 0
    except (ConfigError,Busy,ValueError,OSError) as e:
        print('No se inició/completó la verificación: '+str(e)[:200],file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
