"""Create this module's private configuration; never reads existing credentials."""
import getpass
import json
import os
from pathlib import Path
import secrets

root=Path(__file__).resolve().parents[2]
config=root/'.artex.env'
if config.exists():raise SystemExit('Ya existe .artex.env. No se sobrescribió.')
print('ARTEX queda sin acceso directo a sitios. La IA está apagada salvo configuración explícita.')
key=getpass.getpass('Clave dedicada OpenAI (Enter para dejar IA apagada): ').strip()
model='';budget='0';inp='0';out='0'
if key:
 model=input('Nombre exacto del modelo: ').strip()
 budget=input('Tope TOTAL USD de esta instalación: ').strip()
 inp=input('Tarifa entrada USD / millón de tokens: ').strip()
 out=input('Tarifa salida USD / millón de tokens: ').strip()
 if not model or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in key) or any(float(x)<=0 for x in (budget,inp,out)):raise SystemExit('Configuración incompleta. No se guardó.')
 if any('\n' in x or '\r' in x for x in (model,budget,inp,out)):raise SystemExit('Valor inválido.')
def private_file(path,text):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w')as f:f.write(text)
private_file(config,'\n'.join(['AR_PG_PASSWORD='+secrets.token_urlsafe(32),'AR_PROVIDER_KEY='+key,'AR_MODEL='+model,'AR_BUDGET_USD='+budget,'AR_INPUT_PER_MILLION='+inp,'AR_OUTPUT_PER_MILLION='+out])+'\n')
print('Configuración privada creada. No se inició ningún modelo ni se compró ningún servicio.')
