> Sanitized historical derivative S32; not unmodified raw execution output. Original input: docs/evidence/fresh-phase1-20261024/verification-commands.md. See the provenance catalog in docs/evidence/sanitized/. Personal paths are project-relative or <USER_HOME>; unrelated resources/ports use stable placeholders. Commands assume the project root; statuses, timestamps, counts, lab identities and money are preserved.

# Exact validation commands and execution context

All commands ran from `.`. No dependency installation or Git metadata mutation was performed. Outputs are complete combined terminal output, with current secret values redacted. The file original-after.json is combined terminal output despite its extension; final-runtime.json provides the structured original-state comparison.

## Top-level verification

- `.venv/bin/python .local/fresh_original.py` → `original-before-attempt.txt`; exit `1`.
- `.venv/bin/python .local/fresh_original.py` → `original-before.json`; exit `0`.
- `.venv/bin/ruff format src tests scripts` → `format-initial.txt`; exit `0`.
- `.venv/bin/ruff check src tests scripts` → `lint-initial.txt`; exit `0`.
- `.venv/bin/pytest tests/unit -v -p no:cacheprovider` → `unit-initial.txt`; exit `0`.
- `.venv/bin/python scripts/setup_env.py --env-file .local/fresh-phase1/.env --project dbresilience_fresh_phase1_20261024 --port 55433` → `setup-env.txt`; exit `0`.
- `.venv/bin/ruff format src tests scripts` → `format-final.txt`; exit `0`.
- `.venv/bin/ruff check src tests scripts` → `lint-final.txt`; exit `1`.
- `.venv/bin/pytest tests/unit -v -p no:cacheprovider` → `unit-final.txt`; exit `0`.
- `.venv/bin/ruff check src tests scripts` → `lint-corrected.txt`; exit `0`.
- `.venv/bin/ruff format --check src tests scripts` → `format-check.txt`; exit `0`.
- `bash -n infra/postgres/001-bootstrap.sh scripts/run_phase1_demo.sh` → `shell-check.txt`; exit `0`.
- `.venv/bin/python scripts/validate_fresh_install.py --env-file .local/fresh-phase1/.env --evidence-dir docs/evidence/fresh-phase1-20261024/bootstrap` → `clean-bootstrap.txt`; exit `0`.
- `env DBR_ENV_FILE=.local/fresh-phase1/.env DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s -p no:cacheprovider` → `integration-new-lab.txt`; exit `0`.
- `.venv/bin/python .local/fresh_original.py docs/evidence/fresh-phase1-20261024/original-before.json` → `original-after.json`; exit `0`.
- `.venv/bin/ruff check src tests scripts` → `lint-post-record.txt`; exit `0`.
- `.venv/bin/ruff format --check src tests scripts` → `format-post-record.txt`; exit `0`.
- `.venv/bin/python scripts/validate_fresh_install.py --env-file .local/fresh-phase1/.env --evidence-dir docs/evidence/fresh-phase1-20261024/reuse-refusal` → `reuse-refusal.txt`; exit `1`.
- `.venv/bin/python .local/fresh_postcheck.py` → `final-runtime.json`; exit `0`.
## Clean bootstrap

- `docker ps --all --format '{{.Names}}'` → `containers-before.txt`; exit `0`.
- `docker ps --all --filter label=com.docker.compose.project=dbresilience_fresh_phase1_20261024 --format '{{.ID}}'` → `project-before.txt`; exit `0`.
- `docker volume ls --format '{{.Name}}'` → `volumes-before.txt`; exit `0`.
- `docker network ls --format '{{.Name}}'` → `networks-before.txt`; exit `0`.
- `docker compose --project-name dbresilience_fresh_phase1_20261024 --env-file ./.local/fresh-phase1/.env --file ./compose.yaml config --format json` → `compose-rendered.txt`; exit `0`.
- `docker image inspect --format '{{json .RepoDigests}}' postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc` → `image-before.txt`; exit `0`.
- `docker compose --project-name dbresilience_fresh_phase1_20261024 --env-file ./.local/fresh-phase1/.env --file ./compose.yaml up --detach --no-recreate --no-deps --wait --wait-timeout 90 postgres` → `startup.txt`; exit `0`.
- `docker exec d28803f46f60322bdc82c0f1ec6c3d8de54b2b1e528460390787f05d745cae1c pg_isready -h 127.0.0.1 -p 5432 -U dbresilience_admin -d dbresilience` → `tcp-ready.txt`; exit `0`.
- `./.venv/bin/dbresilience seed` → `seed.txt`; exit `0`.
- `./.venv/bin/dbresilience seed` → `seed-repeat.txt`; exit `0`.
- `./.venv/bin/dbresilience transfer 1 2 12345 44444444-4444-4444-8444-444444444444` → `transfer.txt`; exit `0`.
- `./.venv/bin/dbresilience transfer 1 2 12345 44444444-4444-4444-8444-444444444444` → `retry.txt`; exit `0`.
- `./.venv/bin/dbresilience transfer 1 2 100000 55555555-5555-4555-8555-555555555555` → `insufficient.txt`; exit `2`.
- `./.venv/bin/dbresilience verify-integrity` → `integrity.txt`; exit `0`.
- `docker compose --project-name dbresilience_fresh_phase1_20261024 --env-file ./.local/fresh-phase1/.env --file ./compose.yaml stop --timeout -1 postgres` → `normal-stop.txt`; exit `0`.
- `docker compose --project-name dbresilience_fresh_phase1_20261024 --env-file ./.local/fresh-phase1/.env --file ./compose.yaml up --detach --no-recreate --no-deps --wait --wait-timeout 90 postgres` → `normal-start.txt`; exit `0`.
- `docker compose --project-name dbresilience_fresh_phase1_20261024 --env-file ./.local/fresh-phase1/.env --file ./compose.yaml logs --no-color postgres` → `server-log.txt`; exit `0`.
## Expected resource-reuse refusal

- `docker ps --all --format '{{.Names}}'` → `containers-before.txt`; exit `0`.
- `docker ps --all --filter label=com.docker.compose.project=dbresilience_fresh_phase1_20261024 --format '{{.ID}}'` → `project-before.txt`; exit `0`.
- `docker volume ls --format '{{.Name}}'` → `volumes-before.txt`; exit `0`.
- `docker network ls --format '{{.Name}}'` → `networks-before.txt`; exit `0`.

Bootstrap CLI commands used `DBR_ENV_FILE=./.local/fresh-phase1/.env`. This environment override applies to seed, seed-repeat, transfer, retry, insufficient and integrity entries. The rendering in bootstrap/compose-rendered.txt is sanitized; do not print a real expanded Compose configuration.

## .local/fresh_record.py

```python
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
name,*command=sys.argv[1:]
result=subprocess.run(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
output=result.stdout.decode(errors='replace')
for env in [root/'.env',root/'.local/fresh-phase1/.env']:
    if env.exists():
        for line in env.read_text().splitlines():
            if 'PASSWORD=' in line or 'TOKEN=' in line:
                value=line.split('=',1)[1]
                output=re.sub(re.escape(value[:16])+'[a-f0-9]*','[REDACTED]',output)
folder=root/'docs/evidence/fresh-phase1-20261024'
(folder/name).write_text(output)
with (folder/'commands.jsonl').open('a') as stream:
    stream.write(json.dumps(dict(utc=datetime.datetime.now(datetime.UTC).isoformat(),argv=command,
                                exit_code=result.returncode,output=name))+'\n')
print(output,end='')
raise SystemExit(result.returncode)
```

## .local/fresh_original.py

```python
"""Snapshot both original databases and container state using read-only transactions."""
import hashlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.safety import assert_container
cfg=Config.load(Path('.env'))
container=assert_container(cfg)
fields='{{json .Id}}\n{{json .State.StartedAt}}\n{{json .RestartCount}}\n{{json .Mounts}}\n{{json .NetworkSettings.Ports}}'
values=subprocess.check_output(['docker','inspect','--format',fields,container],text=True).splitlines()
result=dict(zip(['container','started_at','restart_count','mounts','ports'],map(json.loads,values),strict=True))
result['databases']={}
for name in ('dbresilience','dbresilience_test'):
    with connect(replace(cfg,database=name)) as conn,conn.transaction():
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        rows={table:conn.execute(f'SELECT * FROM lab.{table} ORDER BY 1,2').fetchall()
              for table in ('accounts','transfers','ledger_entries')}
        result['databases'][name]={'sha256':hashlib.sha256(json.dumps(rows,default=str,sort_keys=True).encode()).hexdigest(),
            'counts':{table:len(items) for table,items in rows.items()},
            'total_cents':sum(a['balance_cents'] for a in rows['accounts'])}
    with connect(replace(cfg,database=name),admin=True) as conn,conn.transaction():
        conn.execute('SET TRANSACTION READ ONLY')
        result['databases'][name]['cluster']=conn.execute('SELECT system_identifier FROM pg_control_system()').fetchone()['system_identifier']
if len(sys.argv)>1:
    assert result==json.loads(Path(sys.argv[1]).read_text()), 'Original lab changed'
    print('ORIGINAL LAB: complete snapshots, cluster, container, start time, restart count, mounts and ports unchanged',file=sys.stderr)
print(json.dumps(result,indent=2,sort_keys=True))
```

## .local/fresh_postcheck.py

```python
import hashlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
import psycopg
from dbresilience.config import Config, ConfigurationError
from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.safety import assert_container

original=Config.load(Path('.env'))
fresh=Config.load(Path('.local/fresh-phase1/.env'))
result={'project':fresh.project,'volume':fresh.volume,'port':fresh.port,'container':assert_container(fresh)}
result['cross_endpoint_refusal']={}
for admin in (False,True):
    try:
        conn=connect(replace(fresh,port=original.port),admin=admin)
    except psycopg.OperationalError:
        result['cross_endpoint_refusal']['admin' if admin else 'application']=True
    else:
        conn.close()
        raise AssertionError('Fresh credentials authenticated to the original endpoint')
try:
    conn=connect(replace(fresh,project=original.project))
except ConfigurationError:
    result['wrong_project_marker_refused']=True
else:
    conn.close()
    raise AssertionError('Wrong project marker accepted')
with connect(fresh) as conn,conn.transaction():
    conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
    state={table:conn.execute(f'SELECT * FROM lab.{table} ORDER BY 1,2').fetchall()
           for table in ('accounts','transfers','ledger_entries')}
    result['application_connection']={'database':conn.info.dbname,'role':conn.info.user,
                                    'hostaddr':conn.info.hostaddr,'port':conn.info.port}
    result['marker']=conn.execute('SELECT project,phase,database_name FROM lab.lab_metadata').fetchone()
expected=json.loads(Path('docs/evidence/fresh-phase1-20261024/bootstrap/after-restart.json').read_text())
assert json.loads(json.dumps(state,default=str))==expected
result['fresh_application_unchanged_by_integration']=True
result['snapshot_sha256']=hashlib.sha256(json.dumps(state,default=str,sort_keys=True).encode()).hexdigest()
result['integrity']={}
for database in ('dbresilience','dbresilience_test'):
    result['integrity'][database]=verify(replace(fresh,database=database))
    assert result['integrity'][database]['ok']
with connect(fresh,admin=True) as conn,conn.transaction():
    conn.execute('SET TRANSACTION READ ONLY')
    result['cluster']=conn.execute('SELECT system_identifier FROM pg_control_system()').fetchone()['system_identifier']
    result['data_directory']=conn.execute('SHOW data_directory').fetchone()['data_directory']
    result['durability']=conn.execute("SELECT name,setting FROM pg_settings WHERE name IN ('fsync','full_page_writes','synchronous_commit') ORDER BY name").fetchall()
container=result['container']
result['healthcheck']=json.loads(subprocess.check_output(['docker','inspect','--format','{{json .Config.Healthcheck}}',container],text=True))
result['health']=subprocess.check_output(['docker','inspect','--format','{{.State.Health.Status}}',container],text=True).strip()
assert result['health']=='healthy'
result['ports']=json.loads(subprocess.check_output(['docker','inspect','--format','{{json .NetworkSettings.Ports}}',container],text=True))
assert result['ports']=={'5432/tcp':[{'HostIp':'127.0.0.1','HostPort':str(fresh.port)}]}
result['volume_labels']=json.loads(subprocess.check_output(['docker','volume','inspect','--format','{{json .Labels}}',fresh.volume],text=True))
proc=subprocess.run([sys.executable,'.local/fresh_original.py','docs/evidence/fresh-phase1-20261024/original-before.json'],capture_output=True,text=True)
assert proc.returncode==0, 'Original comparison failed'
result['original']=json.loads(proc.stdout)
result['original_unchanged']=True
result['private_modes']={str(path):oct(path.stat().st_mode & 0o777) for path in (Path('.env'),fresh.env_file)}
assert all(value=='0o600' for value in result['private_modes'].values())
result['git_entries']=sorted(p.name for p in Path('.git').iterdir())
result['versions']={}
for name,cmd in {'python':[sys.executable,'--version'],'docker':['docker','--version'],
                 'compose':['docker','compose','version'],'kernel':['uname','-srmo'],
                 'git':['git','--version']}.items():
    result['versions'][name]=subprocess.check_output(cmd,text=True).strip()
result['spec_sha256']=hashlib.sha256(Path('PROJECT_SPEC.md').read_bytes()).hexdigest()
assert result['spec_sha256']=='11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615'
print(json.dumps(result,indent=2,sort_keys=True))
```

The reproducible bootstrap harness is `scripts/validate_fresh_install.py`; its code is part of this deliverable. The local probes above are preserved for independent review, not automatically executed documentation.

## Final static and artifact checks

- `.venv/bin/python scripts/check_secrets.py --env-file .local/fresh-phase1/.env` → `security-scan.txt`; exit `0`.
- `.venv/bin/ruff format --check src tests scripts` → `format-last.txt`; exit `0`.
- `.venv/bin/ruff check src tests scripts` → `lint-last.txt`; exit `0`.
- `.venv/bin/python .local/fresh_artifact_check.py` → `artifacts-final.txt`; exit `0`.
- `.venv/bin/python scripts/check_secrets.py --env-file .local/fresh-phase1/.env` → `secrets-final.txt`; exit `0`.

## .local/fresh_artifact_check.py

```python
import hashlib
import json
import subprocess
from pathlib import Path

root=Path('.')
folder=Path('docs/evidence/fresh-phase1-20261024')
checked=0
for line in Path('docs/evidence/corrections/deliverable-sha256.txt').read_text().splitlines():
    expected,name=line.split('  ',1)
    if name.startswith('docs/evidence/'):
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected, 'Earlier evidence changed: '+name
        checked+=1
print('Previous evidence artifacts unchanged:',checked)
for registry in (folder/'commands.jsonl', folder/'bootstrap/commands.jsonl',folder/'reuse-refusal/commands.jsonl'):
    records=[json.loads(line) for line in registry.read_text().splitlines()]
    assert all((registry.parent/record['output']).exists() for record in records)
    print('Command registry outputs present:',registry,len(records))
expected='11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615'
assert hashlib.sha256(Path('PROJECT_SPEC.md').read_bytes()).hexdigest()==expected
print('PROJECT_SPEC.md unchanged:',expected)
for path in (Path('.env'),Path('.local/fresh-phase1/.env')):
    assert path.stat().st_mode & 0o777==0o600
print('Both private configurations: mode 0600')
result=subprocess.run(['git','--no-optional-locks','status','--short'],capture_output=True,text=True)
assert result.returncode==128
print('Read-only Git status exit:',result.returncode)
print(result.stderr.strip())
assert list(Path('.git').iterdir())==[]
print('Git metadata remains empty; no initialization or index/history validation claimed.')
before=json.loads((folder/'bootstrap/before-restart.json').read_text())
after=json.loads((folder/'bootstrap/after-restart.json').read_text())
assert before==after
print('Independent restart snapshots: equal')
print('Snapshot SHA256:',hashlib.sha256(json.dumps(before,sort_keys=True).encode()).hexdigest())
```

Final manifest verification command: `sha256sum --check docs/evidence/fresh-phase1-20261024/deliverable-sha256.txt`. Its complete output is retained in `.local/fresh-manifest-check.txt`; the manifest excludes itself.
