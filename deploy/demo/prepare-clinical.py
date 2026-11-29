#!/usr/bin/env python3
"""Build and verify the clinical release with intake off. Preparation only."""
import datetime
import fcntl
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / 'deploy/demo'
RUNTIME = DEMO / 'runtime'
VERSION = '0.48.0'
BASE_VERSION = '0.47.0'
BEFORE_MIGRATION = '0057_multiple_future_sessions'
AFTER_MIGRATION = '0061_clinical_appointment_order'
FLAGS = {
    'PATIENT_PORTAL_ENABLED': '1', 'MFA_PASSWORD_ONLY_PILOT': '1',
    'MFA_DEMO_PASSWORD_ONLY': '0', 'MFA_REQUIRE_PRIVILEGED': '1',
    'AI_EXTERNAL_ENABLED': '0', 'CLINICAL_ENABLED': '0', 'CLINICAL_REAL_CASES_ENABLED': '0',
}
runner_path = DEMO / 'redeploy-calendar.py'
spec = importlib.util.spec_from_file_location('release_runner', runner_path)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def image_id(tag):
    return runner.output(['docker','image','inspect',tag,'--format','{{.Id}}'])


def filtered(info):
    parts = Path(info.name).parts
    if '__pycache__' in parts or info.name.endswith('.pyc'):
        return None
    if info.name.startswith('frontend/.next-demo/') and parts[2] in {'cache','diagnostics','trace','trace-build','lock'}:
        return None
    if info.name.startswith('backend/core/') and (parts[-1].startswith('test_') or parts[-1]=='tests.py'):
        return None
    return info


def build(service, base, paths, instructions):
    dockerfile = f'FROM {base}\nLABEL org.opencontainers.image.version="{VERSION}"\n{instructions}\n'.encode()
    tag = f'salud-modelo-demo-{service}:{VERSION}'
    proc = subprocess.Popen(['docker','build','--network=none','--force-rm','-t',tag,'-'],stdin=subprocess.PIPE,cwd=ROOT)
    try:
        with tarfile.open(fileobj=proc.stdin,mode='w|',format=tarfile.GNU_FORMAT) as archive:
            entry=tarfile.TarInfo('Dockerfile')
            entry.size=len(dockerfile)
            archive.addfile(entry,io.BytesIO(dockerfile))
            for source,name in paths:
                archive.add(source,arcname=name,filter=filtered)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f'Could not build {service} image')
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    return image_id(tag)


def compile_frontend(stage):
    for folder in ('app','components','lib','public'):
        shutil.copytree(ROOT/'frontend'/folder,stage/folder)
    for name in ('package.json','package-lock.json','tsconfig.json','next-env.d.ts','next.config.ts','postcss.config.mjs'):
        shutil.copyfile(ROOT/'frontend'/name,stage/name)
    (stage/'node_modules').symlink_to(ROOT/'frontend/node_modules',target_is_directory=True)
    env={
        **{key: value for key,value in os.environ.items() if not key.startswith('NEXT_PUBLIC_') and key != 'FORCE_COLOR'},
        'SALUD_DEMO_BUILD':'1','BACKEND_URL':'http://backend:8000','NEXT_TELEMETRY_DISABLED':'1',
    }
    runner.run(['nice','-n','12','npm','run','build','--','--webpack'],cwd=stage,env=env)
    build_dir=stage/'.next-demo'
    routes=json.loads((build_dir/'routes-manifest.json').read_text())
    if not any(entry.get('destination','').startswith('http://backend:8000/api/') for entries in routes['rewrites'].values() for entry in entries):
        raise RuntimeError('Artifact was compiled for the wrong API upstream')
    if not any('/expediente' in path for path in json.loads((build_dir/'app-path-routes-manifest.json').read_text()).values()):
        raise RuntimeError('The clinical workspace is missing from the frontend artifact')
    return build_dir


def verify_frontend(image):
    code=r'''
const {spawn}=require("node:child_process");
const child=spawn(process.execPath,["node_modules/next/dist/bin/next","start","--hostname","127.0.0.1","--port","3000"]);
let log="";
child.stdout.on("data",part=>{log+=part;});
child.stderr.on("data",part=>{log+=part;});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
(async()=>{
    try {
        for(let attempt=0;attempt<35;attempt++){
            if(child.exitCode!==null)throw Error("Packaged frontend exited");
            try {
                const results=await Promise.all(["/portal","/calendario","/expediente"].map(path=>fetch("http://127.0.0.1:3000"+path)));
                if(results.every(result=>result.status===200)){
                    console.log(JSON.stringify({packaged_frontend_started:true,portal:200,calendar:200,clinical_route:200}));
                    return;
                }
            }catch(error){
                if(child.exitCode!==null)throw error;
            }
            await delay(500);
        }
        throw Error("Packaged routes did not become ready");
    }catch(error){ console.error(error.message,log); process.exitCode=1; }
    finally{ child.kill(); }
})();
'''
    return json.loads(runner.output(['docker','run','--rm','--network','none','--read-only',
        '--tmpfs','/tmp:size=64m,mode=1777',image,'node','-e',code]))


def inspect_source(own):
    for service in ('backend','frontend','worker'):
        kind='backend' if service=='worker' else service
        if own[service]['image']!=image_id(f'salud-modelo-demo-{kind}:{BASE_VERSION}'):
            raise RuntimeError('The running release differs from the expected base')
    for service in ('backend','worker'):
        values=json.loads(runner.output(['docker','inspect',own[service]['id'],'--format','{{json .Config.Env}}']))
        live=dict(item.split('=',1) for item in values)
        if any(live.get(key,'0')!=value for key,value in FLAGS.items()) or live.get('AGENDA_READ_ONLY','0')!='0':
            raise RuntimeError('Running flags differ from the intended release')
    expected=runner.sha(ROOT/'backend/requirements.lock')
    actual=runner.output(['docker','run','--rm','--network','none','--read-only',own['backend']['image'],
        'sha256sum','/tmp/requirements.lock']).split()[0]
    if actual!=expected:
        raise RuntimeError('Backend dependencies changed since the active image')
    old=json.loads(runner.output(['docker','run','--rm','--network','none','--read-only',own['frontend']['image'],
        'node','-p','JSON.stringify(require("./package.json").dependencies)']))
    if old!=json.loads((ROOT/'frontend/package.json').read_text())['dependencies']:
        raise RuntimeError('Frontend dependencies changed since the active image')
    source_modules=ROOT/'frontend/node_modules'
    packages=json.loads((ROOT/'frontend/package.json').read_text())['dependencies']
    check='const names=JSON.parse(process.argv[1]); console.log(JSON.stringify(Object.fromEntries(names.map(n=>[n,require(process.cwd()+"/node_modules/"+n+"/package.json").version]))))'
    installed=json.loads(runner.output(['docker','run','--rm','--network','none','--read-only',own['frontend']['image'],
        'node','-e',check,json.dumps(list(packages))]))
    for name,version in installed.items():
        if json.loads((source_modules/name/'package.json').read_text())['version']!=version:
            raise RuntimeError(f'Frontend runtime version differs from build version for {name}')


def check_isolation(own):
    if own['db']['network_mode']!='none':
        raise RuntimeError('Database does not use the isolated local socket')
    if own['gateway']['ports']!={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':'3117'}]}:
        raise RuntimeError('Unexpected gateway mapping')
    for kind in ('db','backend','frontend','worker'):
        if own[kind]['ports']:
            raise RuntimeError(f'Unexpected published ports for {kind}')
    for service in own.values():
        for mount in service['mounts']:
            if mount['Type']=='volume' and not mount['Name'].startswith(runner.PROJECT+'_'):
                raise RuntimeError('An application uses a foreign volume')


def main():
    os.umask(0o077)
    lock=(RUNTIME/'redeploy.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    before=runner.inventory()
    own={row['service']:row for row in before.values() if row['project']==runner.PROJECT}
    if set(own)!=set(runner.SERVICES):
        raise RuntimeError('Unexpected service inventory')
    check_isolation(own)
    previous=(RUNTIME/'active-release.txt').read_text().strip()
    if not Path(previous).name.startswith(BASE_VERSION+'-'):
        raise RuntimeError('The active release pointer differs from the expected version')
    inspect_source(own)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    folder=RUNTIME/'releases'/f'{VERSION}-{stamp}'
    folder.mkdir()
    with tempfile.TemporaryDirectory(prefix='salud-clinical-build-') as tmp:
        stage=Path(tmp)
        artifact=compile_frontend(stage)
        images={
            'backend':build('backend',f'salud-modelo-demo-backend:{BASE_VERSION}',[
                (ROOT/'backend/config','backend/config'),(ROOT/'backend/core','backend/core'),
                (ROOT/'backend/manage.py','backend/manage.py'),
            ], 'COPY backend/config ./config\nCOPY backend/core ./core\nCOPY backend/manage.py ./manage.py'),
            'frontend':build('frontend',f'salud-modelo-demo-frontend:{BASE_VERSION}',[
                (stage/'package.json','frontend/package.json'),(stage/'next.config.ts','frontend/next.config.ts'),
                (artifact,'frontend/.next-demo'),(stage/'public','frontend/public'),
            ], 'USER root\nRUN rm -rf /app/.next\nCOPY --chown=node:node frontend/package.json frontend/next.config.ts ./\n'
               'COPY --chown=node:node frontend/.next-demo ./.next\nCOPY --chown=node:node frontend/public ./public\nUSER node'),
        }
        (folder/'frontend-build-id.txt').write_text((artifact/'BUILD_ID').read_text())
    runner.write(folder/'frontend-smoke.json',verify_frontend(images['frontend']))
    states={}
    for name,readonly in (('release.compose.json','0'),('rollback.compose.json','1')):
        states[name]={'services':{service:{'image':images['backend' if service=='worker' else service],
            **({'environment':{**FLAGS,'AGENDA_READ_ONLY':readonly}} if service!='frontend' else {})}
            for service in ('backend','frontend','worker')}}
        runner.write(folder/name,states[name])
    backup=folder/'preparation.dump'
    with backup.open('xb') as stream:
        runner.run(runner.compose()+['exec','-T','db','pg_dump','--lock-wait-timeout=2s',
            '-h','/var/run/postgresql','-U','salud_modelo_demo','-d','salud_modelo_demo','-Fc'],stdout=stream)
    runner.run([sys.executable,str(DEMO/'rehearse-health-programs.py'),str(backup),str(folder/'rehearsal.json'),
        '--image',images['backend'],'--require-before',BEFORE_MIGRATION,'--require-after',AFTER_MIGRATION],cwd=ROOT)
    report=json.loads((folder/'rehearsal.json').read_text())
    if not report['restored'] or report['clinical_cases']!=0 or report['backend_image']!=images['backend']:
        raise RuntimeError('The migration rehearsal did not verify the release')
    manifest={
        'project':runner.PROJECT,'domain':'plansaludmodelo.online','version':VERSION,'bootstrap':False,
        'patient_portal_enabled':True,'clinical_enabled':False,'clinical_real_cases_enabled':False,
        'previous_release':previous,'compose_sha256':runner.sha(runner.BASE),'gateway_sha256':runner.sha(DEMO/'gateway.conf'),
        'runner_sha256':runner.sha(runner_path),
        'config_hashes':{name:runner.sha(RUNTIME/name) for name in ('backend.env','database.env')},
        'release_hashes':{name:runner.sha(folder/name) for name in (
            'release.compose.json','rollback.compose.json','rehearsal.json','preparation.dump','frontend-build-id.txt','frontend-smoke.json')},
        'images':images,'before':own,
        'authorization_status':'PREPARATION ONLY. Explicit authorization required for publication. Clinical workflows and real cases disabled.',
    }
    runner.write(folder/'manifest.json',manifest)
    runner.preflight(folder)
    after=runner.inventory()
    if before!=after:
        raise RuntimeError('The running container inventory changed during preparation; recheck')
    runner.write(folder/'validation.json',{'preparation_only':True,'running_containers_unchanged':True,
        'containers_verified':len(before),'core_initial_migration':BEFORE_MIGRATION,'core_latest_migration':AFTER_MIGRATION})
    print('PREPARED_RELEASE='+str(folder))


if __name__=='__main__':
    main()
