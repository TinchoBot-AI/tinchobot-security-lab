"""Local state, immutable request reservations and one active run per store."""
import datetime as dt
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import time
import uuid
from contextlib import contextmanager


class Busy(RuntimeError):pass
class Exhausted(RuntimeError):pass


class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.db() as d:
            d.executescript('''
            CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, config TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,project_id TEXT,started REAL,deadline REAL,status TEXT,requests INTEGER DEFAULT 0,max_requests INTEGER,report TEXT);
            CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,run_id TEXT,path TEXT,identity TEXT,at REAL,state TEXT);
            ''')
            cols={r[1] for r in d.execute('PRAGMA table_info(projects)')}
            if 'schedule_minutes' not in cols:d.execute('ALTER TABLE projects ADD COLUMN schedule_minutes INTEGER DEFAULT 0')
            if 'next_due' not in cols:d.execute('ALTER TABLE projects ADD COLUMN next_due REAL')
        try:os.chmod(self.path,0o600)
        except OSError:pass
    @contextmanager
    def db(self):
        d=sqlite3.connect(self.path,timeout=5);d.row_factory=sqlite3.Row
        try:
            with d:yield d
        finally:d.close()
    def put_project(self,config):
        pid=str(uuid.uuid4())
        with self.db() as d:d.execute('INSERT INTO projects(id,config) VALUES (?,?)',(pid,json.dumps(config)))
        return pid
    def project(self,pid):
        with self.db() as d:r=d.execute('SELECT config FROM projects WHERE id=?',(pid,)).fetchone()
        if not r:raise KeyError('Proyecto no encontrado.')
        return json.loads(r[0])
    def projects(self):
        with self.db() as d:return [{'id':r[0],**json.loads(r[1]),'schedule_minutes':r[2]}for r in d.execute('SELECT id,config,schedule_minutes FROM projects')]
    def schedule(self,pid,minutes):
        if type(minutes) is not int or (minutes!=0 and not 60<=minutes<=10080):raise ValueError('Intervalo: 0 o entre 60 y 10080 minutos.')
        with self.db() as d:
            d.execute('UPDATE projects SET schedule_minutes=?,next_due=? WHERE id=?',(minutes,time.time()+minutes*60 if minutes else None,pid))
    def due(self):
        with self.db() as d:return [(r[0],json.loads(r[1]),r[2])for r in d.execute('SELECT id,config,schedule_minutes FROM projects WHERE schedule_minutes>0 AND next_due<=?',(time.time(),))]
    def start(self,pid,config):
        if shutil.disk_usage(self.path.parent).free<100*1024*1024:raise Busy('Quedan menos de 100 MiB libres. Archivá informes antes de iniciar otro recorrido.')
        now=time.time();rid=str(uuid.uuid4())
        with self.db() as d:
            d.execute('BEGIN IMMEDIATE')
            # An interrupted process does not replay any reservation. Its run
            # becomes interrupted only after the recorded deadline passes.
            d.execute("UPDATE runs SET status='interrupted' WHERE status='running' AND deadline<?",(now,))
            if d.execute("SELECT 1 FROM runs WHERE status='running'").fetchone():raise Busy('Ya hay una verificación en curso.')
            d.execute('INSERT INTO runs(id,project_id,started,deadline,status,max_requests) VALUES(?,?,?,?,?,?)',(rid,pid,now,now+config['max_seconds'],'running',config['max_requests']))
        return rid
    def reserve(self,rid,path,identity):
        qid=str(uuid.uuid4())
        with self.db() as d:
            d.execute('BEGIN IMMEDIATE');r=d.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
            if not r or r['status']!='running' or time.time()>r['deadline'] or r['requests']>=r['max_requests']:
                raise Exhausted('Límite de tiempo o solicitudes alcanzado.')
            # Query strings never enter persisted receipts.
            d.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',(qid,rid,path.split('?',1)[0],identity,time.time(),'reserved'))
            d.execute('UPDATE runs SET requests=requests+1 WHERE id=?',(rid,))
        return qid
    def observed(self,qid,state='observed'):
        with self.db() as d:d.execute("UPDATE receipts SET state=? WHERE id=? AND state='reserved'",(state,qid))
    def finish(self,rid,report):
        with self.db() as d:d.execute("UPDATE runs SET status=?,report=? WHERE id=? AND status='running'",(report['status'],json.dumps(report),rid))
    def runs(self):
        with self.db() as d:return [dict(r)for r in d.execute('SELECT id,project_id,started,status,requests FROM runs ORDER BY started DESC LIMIT 100')]
    def run(self,rid):
        with self.db() as d:r=d.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
        if not r:raise KeyError('Verificación no encontrada.')
        out=dict(r);out['report']=json.loads(out['report']) if out['report'] else None;return out


def access_token(directory):
    path=Path(directory)/'access-token';path.parent.mkdir(parents=True,exist_ok=True)
    try:
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'w')as f:f.write(secrets.token_urlsafe(32))
    except FileExistsError:pass
    return path.read_text().strip()
