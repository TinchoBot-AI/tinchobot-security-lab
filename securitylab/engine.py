"""Deterministic observations, not an exploitation or remediation engine."""
import datetime as dt
import hashlib
from html.parser import HTMLParser
import json
import os
import re
import time
from urllib.parse import urljoin,urlsplit
from . import net
from .config import in_scope,path_ok
from .report import save_reports
from .store import Exhausted


class Page(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.forms=[];self.current=None;self.insecure=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='a' and a.get('href'):self.links.append(a['href'])
        if tag in ('script','iframe','img','link'):
            src=a.get('src') or a.get('href','')
            if src.startswith('http://'):self.insecure.append(tag)
        if tag=='form':self.current={'method':a.get('method','get').lower(),'action':a.get('action',''),'password':False};self.forms.append(self.current)
        if tag=='input' and a.get('type','').lower()=='password' and self.current:self.current['password']=True
    def handle_endtag(self,tag):
        if tag=='form':self.current=None


def extract(value,path):
    if not path:return value
    for part in path.split('.'):
        if isinstance(value,list) and part.isdigit():value=value[int(part)]
        elif isinstance(value,dict):value=value[part]
        else:raise KeyError('Unexpected JSON shape')
    return value


def execute(store,rid,config,reports_dir):
    findings=[];observations=[];seen=set();pending=[];cache={};started=time.time()
    def finding(rule,severity,title,detail,fix,path,qid):
        safe=path.split('?',1)[0];key=(rule,safe)
        if key in seen:return
        seen.add(key);findings.append({'rule':rule,'severity':severity,'title':title,'detail':detail,'remediation':fix,'path':safe,'receipt_id':qid})
    def request(path,identity='anonymous'):
        key=(path,identity)
        if key in cache:return cache[key]
        qid=store.reserve(rid,path,identity);token=None
        if identity!='anonymous':
            token=os.environ.get(config['identities'][identity])
            if not token:
                store.observed(qid,'missing_identity');observations.append({'receipt_id':qid,'path':path.split('?',1)[0],'identity':identity,'state':'missing_identity'});cache[key]=(None,qid);return None,qid
        try:
            remaining=store.run(rid)['deadline']-time.time()
            c={**config,'timeout_seconds':max(.1,min(config['timeout_seconds'],remaining))}
            result=net.fetch(c,path,token=token)
            store.observed(qid);record={'receipt_id':qid,'path':path.split('?',1)[0],'identity':identity,'state':'observed','status':result['status'],'body_sha256':result['body_sha256'],'truncated':result['truncated']}
            # Only selected defensive headers, never Set-Cookie/Authorization/Location.
            safe_headers={'content-type','content-security-policy','x-content-type-options','x-frame-options','strict-transport-security','referrer-policy','permissions-policy'}
            record['headers']={k.lower():re.sub(r"'nonce-[^']*'", "'nonce-[redacted]'", v[:2048]) for k,v in result['headers'] if k.lower() in safe_headers}
            observations.append(record);cache[key]=(result,qid);return result,qid
        except Exception as e:
            store.observed(qid,'error');observations.append({'receipt_id':qid,'path':path.split('?',1)[0],'identity':identity,'state':'error','error_type':type(e).__name__})
            cache[key]=(None,qid);return None,qid
        finally:time.sleep(.25)
    queue=list(config['paths']);pages=0
    try:
        while queue and pages<config['max_pages']:
            path=queue.pop(0);pages+=1
            result,qid=request(path)
            if result is None:continue
            if not 200<=result['status']<300:pending.append('Ruta sin contenido verificado: '+path.split('?',1)[0])
            h={k.lower():v for k,v in result['headers']};ctype=h.get('content-type','').lower()
            if config['scheme']=='http':finding('TLS-TRANSPORT','medium','El recorrido usa HTTP','El contenido viaja sin TLS en este destino. En una demo local puede ser intencional.','Publicar HTTPS con un certificado válido antes de usar datos reales.',path,qid)
            if config['scheme']=='https' and not h.get('strict-transport-security'):finding('HTTP-HSTS','low','HSTS no observado','La respuesta HTTPS no incluye Strict-Transport-Security.','Revisar HSTS para el dominio después de validar HTTPS y sus subdominios.',path,qid)
            if h.get('x-content-type-options','').lower()!='nosniff':finding('HTTP-NOSNIFF','low','Falta nosniff','La respuesta no declara X-Content-Type-Options: nosniff.','Añadir nosniff junto a tipos de contenido correctos.',path,qid)
            if 'html' not in ctype:continue
            policy=h.get('content-security-policy','')
            if not policy:finding('CSP-MISSING','medium','No se observó una política CSP','La respuesta HTML no declara Content-Security-Policy. No demuestra por sí sola una vulnerabilidad XSS.','Diseñar y probar una CSP compatible con la aplicación.',path,qid)
            if "'unsafe-eval'" in policy:finding('CSP-EVAL','medium','CSP permite eval','La política incluye unsafe-eval.','Retirar eval y probar las funciones de la aplicación antes de endurecer la política.',path,qid)
            if "'unsafe-inline'" in policy and 'nonce-' not in policy and 'sha256-' not in policy:finding('CSP-INLINE','medium','Scripts inline sin autorización individual','Se observó unsafe-inline sin nonce o hash en la política.','Usar nonces por respuesta o hashes revisados y mantener pruebas de navegador.',path,qid)
            if not h.get('x-frame-options') and 'frame-ancestors' not in policy:finding('HTTP-FRAME','low','Protección de encuadre no observada','No se observó X-Frame-Options ni frame-ancestors.','Definir qué sitios pueden embeber esta pantalla.',path,qid)
            if not h.get('referrer-policy'):finding('HTTP-REFERRER','low','Política de referentes no observada','El documento no declara Referrer-Policy.','Definir una política compatible, como strict-origin-when-cross-origin.',path,qid)
            for name,value in result['headers']:
                if name.lower()!='set-cookie':continue
                flags=value.lower()
                if config['scheme']=='https' and '; secure' not in flags:finding('COOKIE-SECURE','medium','Cookie sin Secure','Se observó una cookie sin Secure. No se guardó su valor.','Revisar las cookies que transportan sesión y restringirlas a HTTPS.',path,qid)
                if '; httponly' not in flags:finding('COOKIE-HTTPONLY','low','Revisar acceso JavaScript a cookies','Se observó una cookie sin HttpOnly. Puede ser intencional si no es una cookie de sesión.','Marcar como HttpOnly las cookies de autenticación.',path,qid)
            page=Page()
            try:page.feed(result['body'].decode('utf-8',errors='replace'))
            except Exception:continue
            if page.insecure and config['scheme']=='https':finding('HTML-MIXED','medium','Recursos HTTP en una página HTTPS','Se observaron referencias a recursos HTTP; no se consultaron esos terceros.','Servir recursos por HTTPS y comprobar bloqueos en el navegador.',path,qid)
            for form in page.forms:
                if not form['password']:continue
                if form['method']=='get':finding('FORM-PASSWORD-GET','high','Formulario de contraseña con método GET','El marcado indica que la contraseña podría terminar en una URL. El formulario no se envió.','Usar POST por HTTPS y evitar registrar credenciales en URLs.',path,qid)
                destination=urlsplit(urljoin(config['origin']+path,form['action']))
                if destination.scheme!='https' and config['scheme']=='https':finding('FORM-INSECURE','high','Formulario sensible con destino HTTP','Un formulario de contraseña apunta a HTTP. No se envió.','Cambiar el destino a HTTPS y verificarlo sin usar credenciales reales.',path,qid)
            if config['crawl']:
                for href in page.links:
                    u=urlsplit(urljoin(config['origin']+path,href));p=u.path or '/'
                    if u.scheme!=config['scheme'] or u.netloc!=urlsplit(config['origin']).netloc or u.query or u.fragment:continue
                    if in_scope(config,p) and p not in config['paths'] and p not in queue and (p,'anonymous') not in cache:
                        if len(queue)<30:queue.append(p)
                        elif 'Más enlaces que el límite de cola.' not in pending:pending.append('Más enlaces que el límite de cola.')
        pending.extend(queue)
        for case in config['api_checks']:
            result,qid=request(case['path'],case['identity'])
            if result is None:pending.append('API: '+case['name']);continue
            try:value=extract(json.loads(result['body']),case['json_path'])
            except (ValueError,KeyError,IndexError,RecursionError):value=object()
            if case['expect']=='deny':passed=result['status'] in (401,403,404) or (result['status']==200 and value==[])
            elif case['expect']=='ok':passed=200<=result['status']<300
            else:passed=(result['status']==200 and isinstance(value,str) and any(x in value for x in ('*','•')) and len(re.findall(r'[A-Za-z0-9]',value))<=8)
            next(x for x in observations if x['receipt_id']==qid).setdefault('contracts',[]).append({'name':case['name'],'expected':case['expect'],'passed':passed})
            if not passed:finding('API-CONTRACT-'+hashlib.sha256(case['name'].encode()).hexdigest()[:10],'high','Contrato API incumplido: '+case['name'],'La respuesta no coincide con el permiso o máscara esperados. No se conservó el contenido.','Reproducir con cuentas ficticias, corregir la autorización o proyección de campos y repetir el contrato.',case['path'],qid)
    except Exhausted:
        pending.append('Se alcanzó un límite antes de completar el recorrido.')
    except Exception:
        pending.append('Error interno; revisar el estado local sin repetir operaciones automáticamente.')
    errors=sum(x['state']!='observed' or x.get('truncated',False) for x in observations)
    status='partial' if pending or errors else 'completed'
    report={'id':rid,'project':config['name'],'target':config['target'],'origin':config['origin'],'completed_at':dt.datetime.now(dt.timezone.utc).isoformat(),
      'status':status,'requests':store.run(rid)['requests'],'findings':findings,'observations':observations,'unchecked':pending,
      'coverage_note':f'{pages} páginas intentadas; {len(config["api_checks"])} contratos API configurados; {errors} observaciones incompletas. Solo lectura, sin envío de formularios, herramientas de explotación ni cambios.',
      'model_cost_usd':0,'raw_bodies_saved':False,'automatic_retries':False,'full_security_certification':False}
    save_reports(reports_dir,report);store.finish(rid,report);return report
