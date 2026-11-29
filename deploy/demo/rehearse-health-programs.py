#!/usr/bin/env python3
"""Restore only a project backup into a disposable, private PostgreSQL cluster.
Checks original rows/columns survive the additive upgrade; never targets the live DB.
"""
import argparse,getpass,hashlib,json,os,re,secrets,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PYTHON=ROOT/'backend/.venv/bin/python'
PG=Path('/usr/lib/postgresql/16/bin')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('backup',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--image')
    parser.add_argument('--require-before')
    parser.add_argument('--require-after')
    args=parser.parse_args()
    if args.image and not re.fullmatch(r'sha256:[0-9a-f]{64}',args.image):
        raise RuntimeError('Expected an immutable image identifier')
    backup=args.backup.resolve();output=args.output.resolve()
    if not backup.is_relative_to(ROOT/'deploy/demo/runtime') or not output.is_relative_to(ROOT/'deploy/demo/runtime'):raise RuntimeError('Use only project runtime paths')
    with tempfile.TemporaryDirectory(prefix='salud-upgrade-') as folder:
        work=Path(folder);(work/'socket').mkdir(mode=0o700)
        env={**{k:v for k,v in os.environ.items() if not k.startswith('PG')},'PGHOST':str(work/'socket'),'PGDATABASE':'salud_upgrade_rehearsal','PGUSER':getpass.getuser(),'PGPASSWORD':'','PGPORT':'5432','DJANGO_SECRET_KEY':secrets.token_urlsafe(48),'AI_EXTERNAL_ENABLED':'0','PATIENT_PORTAL_ENABLED':'0','PRIVATE_STORAGE':str(work/'private'),'MFA_REQUIRE_PRIVILEGED':'0'}
        env.update(CLINICAL_ENABLED='0',CLINICAL_REAL_CASES_ENABLED='0')
        started=False
        try:
            subprocess.run([str(PG/'initdb'),'-D',str(work/'pg'),'-A','trust','--no-locale','--encoding=UTF8'],check=True,stdout=subprocess.DEVNULL)
            subprocess.run([str(PG/'pg_ctl'),'-D',str(work/'pg'),'-l',str(work/'pg.log'),'-o',f'-k {work}/socket -h ""','start'],check=True,stdout=subprocess.DEVNULL);started=True
            subprocess.run([str(PG/'createdb'),env['PGDATABASE']],env=env,check=True)
            subprocess.run([str(PG/'pg_restore'),'--exit-on-error','--no-owner','--no-acl','--dbname',env['PGDATABASE'],str(backup)],env=env,check=True)
            code=r'''
import hashlib,json,os,subprocess,sys
import psycopg
from psycopg import sql
from pathlib import Path
conn=psycopg.connect('')
records=[]
with conn.cursor() as cur:
    cur.execute("SELECT name FROM django_migrations WHERE app='core' ORDER BY name DESC LIMIT 1")
    prior=cur.fetchone()[0]
    if os.environ.get('REHEARSAL_REQUIRE_BEFORE') and prior!=os.environ['REHEARSAL_REQUIRE_BEFORE']:
        raise RuntimeError('Unexpected pre-upgrade core migration: '+prior)
with conn.cursor() as cur:
    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename<>'django_migrations' ORDER BY tablename")
    for (table,) in cur.fetchall():
        cur.execute("SELECT a.attname FROM pg_index i JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=ANY(i.indkey) WHERE i.indrelid=%s::regclass AND i.indisprimary",(table,))
        keys=[row[0] for row in cur.fetchall()]
        if len(keys)!=1:raise RuntimeError('Expected single primary key: '+table)
        key=keys[0]
        cur.execute(sql.SQL('SELECT * FROM {} ORDER BY {}').format(sql.Identifier(table),sql.Identifier(key)))
        rows=cur.fetchall();columns=[c.name for c in cur.description]
        if rows:
            records.append((table,key,columns,rows))
conn.close()
manage='manage.py' if os.environ.get('REHEARSAL_IN_IMAGE') else 'backend/manage.py'
subprocess.run([sys.executable,manage,'migrate','--noinput'],check=True)
subprocess.run([sys.executable,manage,'check'],check=True)
subprocess.run([sys.executable,manage,'migrate','--check'],check=True)
conn=psycopg.connect('');preserved=0
with conn.cursor() as cur:
    for table,key,columns,rows in records:
        pk=columns.index(key);ids=[r[pk] for r in rows]
        cur.execute(sql.SQL('SELECT {} FROM {} WHERE {}=ANY(%s) ORDER BY {}').format(sql.SQL(',').join(map(sql.Identifier,columns)),sql.Identifier(table),sql.Identifier(key),sql.Identifier(key)),(ids,))
        after=cur.fetchall()
        if rows!=after:raise RuntimeError('Original rows changed in '+table)
        preserved+=len(rows)
    cur.execute("SELECT name FROM django_migrations WHERE app='core' ORDER BY name")
    migrations=[r[0] for r in cur.fetchall()]
if os.environ.get('REHEARSAL_REQUIRE_AFTER') and migrations[-1]!=os.environ['REHEARSAL_REQUIRE_AFTER']:
    raise RuntimeError('Unexpected post-upgrade core migration: '+migrations[-1])
result={'restored':True,'original_populated_tables_verified':len(records),'original_rows_preserved':preserved,'core_initial_migration':prior,'core_latest_migration':migrations[-1],'patient_intake_enabled':False,'external_ai_enabled':False,'database_transport':'private Unix socket; no TCP'}
if os.environ.get('REHEARSAL_IN_IMAGE'):
    from django.conf import settings
    if settings.CLINICAL_ENABLED or settings.CLINICAL_REAL_CASES_ENABLED:
        raise RuntimeError('Clinical intake must be disabled')
    with conn.cursor() as cur:
        cur.execute('SELECT count(*) FROM core_clinicalepisode')
        if cur.fetchone()[0]:
            raise RuntimeError('Unexpected clinical cases after migration')
    result.update(clinical_enabled=False,clinical_real_cases_enabled=False,clinical_cases=0)
Path(os.environ['REHEARSAL_OUTPUT']).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
'''
            metadata={'REHEARSAL_REQUIRE_BEFORE':args.require_before or '','REHEARSAL_REQUIRE_AFTER':args.require_after or ''}
            if args.image:
                contained={key:env[key] for key in ('PGDATABASE','PGUSER','PGPASSWORD','PGPORT','DJANGO_SECRET_KEY',
                    'AI_EXTERNAL_ENABLED','PATIENT_PORTAL_ENABLED','MFA_REQUIRE_PRIVILEGED','CLINICAL_ENABLED','CLINICAL_REAL_CASES_ENABLED')}
                contained.update(metadata,PGHOST='/rehearsal-socket',PRIVATE_STORAGE='/tmp/private',
                    REHEARSAL_IN_IMAGE='1',REHEARSAL_OUTPUT='/tmp/migration-report.json')
                command=['docker','run','--rm','--network','none','--read-only','--tmpfs','/tmp',
                    '--user',f'{os.getuid()}:{os.getgid()}','--mount',f'type=bind,source={work/"socket"},target=/rehearsal-socket,readonly']
                for key in contained:
                    command.extend(['-e',key])
                result=subprocess.run([*command,args.image,'python','-c',code],env={**os.environ,**contained},
                    check=True,text=True,stdout=subprocess.PIPE)
                contents=json.loads(result.stdout.splitlines()[-1])
                contents['backend_image']=args.image
                with output.open('x') as stream:
                    json.dump(contents,stream,indent=2);stream.write('\n')
                print(json.dumps(contents))
            else:
                subprocess.run([str(PYTHON),'-c',code],cwd=ROOT,env={**env,**metadata,'REHEARSAL_OUTPUT':str(output)},check=True)
        finally:
            if started:subprocess.run([str(PG/'pg_ctl'),'-D',str(work/'pg'),'stop','-m','fast'],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':main()
