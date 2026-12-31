"""Portable, script-free HTML, JSON and SARIF. No raw target bodies or tokens."""
import html
import json
from pathlib import Path


def render(report):
    esc=lambda v:html.escape(str(v),quote=True)
    cards=''.join('<article><span class="tag">'+esc(f['severity'])+'</span><h2>'+esc(f['title'])+'</h2><p>'+esc(f['detail'])+'</p><p><strong>Acción:</strong> '+esc(f['remediation'])+'</p><small>'+esc(f['path'])+' · '+esc(f['receipt_id'])+'</small></article>'for f in report['findings'])
    observations=''.join('<tr><td>'+esc(x['path'])+'</td><td>'+esc(x.get('status','—'))+'</td><td>'+esc(x['state'])+'</td></tr>'for x in report['observations'])
    return '''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Informe · TinchoBot Security Lab</title><style>body{font:16px/1.6 system-ui;background:#f3f7fa;color:#19232d;max-width:1000px;padding:40px 24px;margin:auto}h1{font-size:38px;line-height:1.15}header{border-top:6px solid #00c8ed;padding-top:24px}article,section{background:white;border:1px solid #dde7ed;border-radius:16px;padding:24px;margin:18px 0}.tag{color:#075b70;font-weight:700}small{word-break:break-all;color:#596b78}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid #dde7ed}code{word-break:break-all}</style><header><p>TINCHOBOT · SECURITY LAB</p><h1>'''+esc(report['project'])+'''</h1><p>'''+esc(report['target'])+' · '+esc(report['completed_at'])+'''</p><p>Estado: <strong>'''+esc(report['status'])+'''</strong>. Solicitudes: '''+str(report['requests'])+''' · IA: US$0.</p></header><section><strong>Qué demuestra</strong><p>Observaciones HTTP y contratos de lectura de este recorrido. No certifica ausencia de vulnerabilidades ni prueba funciones que no se ejercitaron.</p><p>'''+esc(report['coverage_note'])+'''</p></section>'''+(cards or '<section>No se detectaron observaciones con estas reglas. Revisá igualmente la cobertura.</section>')+'''<section><h2>Evidencia</h2><table><tr><th>Ruta</th><th>HTTP</th><th>Resultado</th></tr>'''+observations+'''</table></section></html>'''


def sarif(report):
    rules={f['rule']:f for f in report['findings']}
    return {'version':'2.1.0','$schema':'https://json.schemastore.org/sarif-2.1.0.json','runs':[{'tool':{'driver':{'name':'TinchoBot Security Lab','version':'0.1.0','informationUri':'https://github.com/TinchoBot-AI/tinchobot-security-lab','rules':[{'id':k,'shortDescription':{'text':v['title']}}for k,v in rules.items()]}},'results':[{'ruleId':f['rule'],'level':'error' if f['severity']=='high' else ('warning' if f['severity']=='medium' else 'note'),'message':{'text':f['detail']+' '+f['remediation']},'locations':[{'physicalLocation':{'artifactLocation':{'uri':report['origin']+f['path']}}}]}for f in report['findings']]}]}


def save_reports(root,report):
    directory=Path(root)/report['id'];directory.mkdir(parents=True,exist_ok=False)
    (directory/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    (directory/'report.html').write_text(render(report),encoding='utf-8')
    (directory/'report.sarif').write_text(json.dumps(sarif(report),ensure_ascii=False,indent=2),encoding='utf-8')
    return directory
