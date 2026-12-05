> Sanitized historical derivative S11; not unmodified raw execution output. Original input: docs/evidence/corrections/verification-commands.md. See the provenance catalog in docs/evidence/sanitized/. Personal paths are project-relative or <USER_HOME>; unrelated resources/ports use stable placeholders. Commands assume the project root; statuses, timestamps, counts, lab identities and money are preserved.

# Corrective verification commands and local probe sources

Commands ran from `.`. `commands.jsonl` records exact argv, UTC completion time, exit code and complete output path. The wrapper captures combined stdout/stderr and sanitizes current local secrets before storing output. The first Docker preflight failed in the sandbox; runtime verification then used approved access.

- `.venv/bin/ruff format src tests scripts` → `format.txt` (exit 0).
- `.venv/bin/ruff check src tests scripts` → `lint-initial.txt` (exit 0).
- `.venv/bin/pytest tests/unit -v -p no:cacheprovider` → `unit-initial.txt` (exit 0).
- `.venv/bin/python .local/corrective_preflight.py` → `preflight-attempt.txt` (exit 1).
- `.venv/bin/python .local/corrective_preflight.py` → `preflight-before.json` (exit 0).
- `.venv/bin/python -m pip check` → `dependency-check.txt` (exit 0).
- `.venv/bin/python -m pip install --dry-run --ignore-installed --no-index --find-links .local/wheels --only-binary=:all: --require-hashes -r requirements.lock` → `lock-resolution.txt` (exit 0).
- `.venv/bin/ruff format src tests scripts` → `format-final.txt` (exit 0).
- `.venv/bin/ruff check src tests scripts` → `lint-final.txt` (exit 0).
- `.venv/bin/pytest tests/unit -v -p no:cacheprovider` → `unit-final.txt` (exit 0).
- `.venv/bin/python .local/corrective_skip_validation.py` → `skipped-restart.txt` (exit 0).
- `.venv/bin/python .local/corrective_healthcheck.py` → `healthcheck-application.txt` (exit 0).
- `env DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s -p no:cacheprovider` → `integration-final.txt` (exit 0).
- `.venv/bin/ruff format --check src tests scripts` → `format-check.txt` (exit 0).
- `bash -n scripts/check_environment.sh scripts/run_phase1_demo.sh infra/postgres/001-bootstrap.sh` → `shell-check.txt` (exit 0).
- `.venv/bin/python .local/corrective_final_runtime.py` → `runtime-after.json` (exit 0).

The user separately authorized resets of `dbresilience_test`, a graceful container replacement to apply the healthcheck, and the normal restart test. The application database was compared before and after and never reset. The following local execution probes are preserved as audit evidence, not automatically executed documentation or installed application modules.

## .local/corrective_run.py

```python
"""Record corrective verification commands and sanitized complete output locally."""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
name, *command = sys.argv[1:]
result = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
output = result.stdout.decode(errors='replace')
for line in (root / '.env').read_text().splitlines():
    if 'PASSWORD=' in line or 'TOKEN=' in line:
        secret = line.split('=', 1)[1]
        output = re.sub(re.escape(secret[:16]) + '[a-f0-9]*', '[REDACTED]', output)
path = root / 'docs/evidence/corrections' / name
path.write_text(output)
with (path.parent / 'commands.jsonl').open('a') as stream:
    stream.write(json.dumps({'utc': datetime.datetime.now(datetime.UTC).isoformat(),
                             'cwd': str(root), 'argv': command,
                             'exit_code': result.returncode, 'output': name}) + '\n')
print(output, end='')
raise SystemExit(result.returncode)
```

## .local/corrective_preflight.py

```python
"""Read-only identities, snapshots and effective/desired healthchecks; no credentials printed."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.safety import COMPOSE, assert_container

config = Config.load()
container = assert_container(config)
def docker_json(args):
    return json.loads(subprocess.check_output(args, text=True))
actual = docker_json(['docker', 'inspect', '--format', '{{json .Config.Healthcheck}}', container])
desired = docker_json([*COMPOSE, 'config', '--format', 'json'])['services']['postgres']['healthcheck']
result = {'container': container, 'actual_healthcheck': actual, 'desired_healthcheck': desired,
          'databases': {}}
for test in (False, True):
    cfg = Config.load(test=test)
    with connect(cfg) as conn, conn.transaction():
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        info = dict(database=conn.info.dbname, role=conn.info.user,
                    hostaddr=conn.info.hostaddr, port=conn.info.port)
        assert info == dict(database=cfg.database, role='dbresilience_app',
                            hostaddr='127.0.0.1', port=cfg.port)
        rows = {table: conn.execute(f'SELECT * FROM lab.{table} ORDER BY 1,2').fetchall()
                for table in ('accounts', 'transfers', 'ledger_entries')}
        info['snapshot_sha256'] = hashlib.sha256(json.dumps(rows, default=str, sort_keys=True).encode()).hexdigest()
        info['counts'] = {table: len(data) for table,data in rows.items()}
        info['total_cents'] = sum(row['balance_cents'] for row in rows['accounts'])
        info['version'] = conn.execute('SELECT version() AS version').fetchone()['version']
        info['roles'] = conn.execute("SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()
        assert not any(info['roles'].values())
    with connect(cfg, admin=True) as conn, conn.transaction():
        conn.execute('SET TRANSACTION READ ONLY')
        assert conn.info.user == 'dbresilience_admin' and conn.info.dbname == cfg.database
        info['cluster'] = conn.execute('SELECT system_identifier FROM pg_control_system()').fetchone()['system_identifier']
        info['data_directory'] = conn.execute('SHOW data_directory').fetchone()['data_directory']
    result['databases'][cfg.database] = info
if len(sys.argv) > 1:
    before = json.loads(Path(sys.argv[1]).read_text())
    assert before['databases']['dbresilience'] == result['databases']['dbresilience'], 'Application data/identity changed'
    result['application_unchanged'] = True
print(json.dumps(result, indent=2, sort_keys=True))
```

## .local/corrective_skip_validation.py

```python
"""Prove the real opted-out test leaves both database snapshots and container unchanged."""
import json
import os
import subprocess
import sys
from pathlib import Path

before = json.loads(Path('docs/evidence/corrections/preflight-before.json').read_text())
command = [sys.executable, '-m', 'pytest', 'tests/integration/test_z_restart.py', '-v', '-p', 'no:cacheprovider']
print('COMMAND: ' + json.dumps(command), flush=True)
subprocess.run(command, env={**os.environ, 'DBR_INTEGRATION':'1', 'DBR_RESTART':'0'}, check=True)
after = json.loads(subprocess.check_output([sys.executable, '.local/corrective_preflight.py'], text=True))
assert before['databases'] == after['databases']
assert before['container'] == after['container']
print('SKIP SIDE EFFECT CHECK: both complete snapshots, cluster, and container unchanged')
```

## .local/corrective_healthcheck.py

```python
"""Apply the authorized healthcheck change using graceful shutdown and the existing volume."""
import json
import subprocess
import sys
from pathlib import Path
from dbresilience.config import Config
from dbresilience.safety import COMPOSE, assert_container

config = Config.load()
old = assert_container(config)
before = json.loads(Path('docs/evidence/corrections/preflight-before.json').read_text())
def run(command):
    print('COMMAND: ' + json.dumps(command), flush=True)
    subprocess.run(command, check=True)
run([*COMPOSE, 'stop', '--timeout', '-1', 'postgres'])
assert assert_container(config) == old
run([*COMPOSE, 'up', '--detach', '--no-deps', '--wait', '--wait-timeout', '90', 'postgres'])
new = assert_container(config)
after = json.loads(subprocess.check_output([sys.executable, '.local/corrective_preflight.py',
    'docs/evidence/corrections/preflight-before.json'], text=True))
assert before['databases'] == after['databases'], 'Existing data or cluster identity changed'
assert after['actual_healthcheck']['Test'] == after['desired_healthcheck']['test']
status = subprocess.check_output(['docker', 'inspect', '--format', '{{.State.Health.Status}}', new],text=True).strip()
assert status == 'healthy'
run(['docker', 'exec', new, 'pg_isready', '-h', '127.0.0.1', '-p', '5432', '-U', 'dbresilience_admin', '-d', 'dbresilience'])
print(json.dumps({'old_container': old, 'new_container': new, 'health': status,
                  'both_database_snapshots_and_cluster_unchanged': True,
                  'effective_healthcheck': after['actual_healthcheck']}, indent=2))
```

## .local/corrective_final_runtime.py

```python
import json
import subprocess
import sys
from pathlib import Path
from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.safety import assert_container

before = json.loads(Path('docs/evidence/corrections/preflight-before.json').read_text())
after = json.loads(subprocess.check_output([sys.executable, '.local/corrective_preflight.py',
    'docs/evidence/corrections/preflight-before.json'], text=True))
container = assert_container(Config.load())
assert after['actual_healthcheck']['Test'] == after['desired_healthcheck']['test']
for test in (False, True):
    cfg = Config.load(test=test)
    report = verify(cfg)
    assert report['ok']
    after['databases'][cfg.database]['integrity'] = report
with connect(Config.load(), admin=True) as conn, conn.transaction():
    conn.execute('SET TRANSACTION READ ONLY')
    after['durability'] = conn.execute("SELECT name, setting FROM pg_settings WHERE name IN ('fsync','synchronous_commit','full_page_writes') ORDER BY name").fetchall()
    assert all(row['setting'] == 'on' for row in after['durability'])
after['health'] = subprocess.check_output(['docker','inspect','--format','{{.State.Health.Status}}',container],text=True).strip()
assert after['health'] == 'healthy'
after['ports'] = json.loads(subprocess.check_output(['docker','inspect','--format','{{json .NetworkSettings.Ports}}',container],text=True))
assert after['ports'] == {'5432/tcp':[{'HostIp':'127.0.0.1','HostPort':str(Config.load().port)}]}
after['volume'] = 'dbresilience_lab_pgdata'
after['git'] = {}
for command in (['git','status','--short'], ['git','diff','--stat']):
    result = subprocess.run(command,text=True,capture_output=True)
    after['git'][' '.join(command)] = {'exit_code':result.returncode,'output':result.stdout + result.stderr}
after['git']['dot_git_entries'] = sorted(p.name for p in Path('.git').iterdir())
after['spec_sha256'] = __import__('hashlib').sha256(Path('PROJECT_SPEC.md').read_bytes()).hexdigest()
assert after['spec_sha256'] == '11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615'
for command in (['docker','--version'],['docker','compose','version'],['git','--version'],['uname','-srmo']):
    after[' '.join(command)] = subprocess.check_output(command,text=True).strip()
print(json.dumps(after,indent=2,sort_keys=True))
```

## Final security commands

- `.venv/bin/python scripts/check_secrets.py` → `secret-scan.txt` (exit 0).
- `.venv/bin/python .local/corrective_security.py` → `security-final.txt` (exit 0).

## .local/corrective_security.py

```python
import hashlib
import re
import stat
import subprocess
import sys
from pathlib import Path

subprocess.run([sys.executable, 'scripts/check_secrets.py'], check=True)
mode = stat.S_IMODE(Path('.env').stat().st_mode)
assert mode == 0o600
print(f'.env permissions: {mode:04o}; current configuration is excluded from deliverable scans.')
ignored = Path('.gitignore').read_text().splitlines()
assert all(rule in ignored for rule in ['.env', '.env.*', '!.env.example', '.venv/', '.local/'])
print('Expected .gitignore rules present; Git index/history verification unavailable.')
excluded = {'.local','.venv','.git','.env','.aws','.codex','.agents','__pycache__','.pytest_cache','.ruff_cache'}
patterns = [r'postgres(?:ql)?://[^/\s:]+:[^@\s]+@',
            r'(?i)(?:password|DBR_APP_PASSWORD|DBR_ADMIN_PASSWORD|DBR_LAB_TOKEN)\s*[=:]\s*[\"\x27]?([a-f0-9]{32,})']
violations=[]
for path in Path('.').rglob('*'):
    if any(part in excluded or part.endswith('.egg-info') for part in path.parts) or not path.is_file():
        continue
    content=path.read_text(errors='replace')
    if any(re.search(pattern,content) for pattern in patterns):
        violations.append(str(path))
assert not violations, 'Credential-shaped content in: '+', '.join(violations)
print('Additional credential-shaped URI/hex-assignment scan: no matches.')
expected='11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615'
assert hashlib.sha256(Path('PROJECT_SPEC.md').read_bytes()).hexdigest()==expected
print('PROJECT_SPEC.md unchanged: '+expected)
for path in Path('.local/corrective-baseline/docs/evidence').rglob('*'):
    if path.is_file():
        original=Path('docs/evidence')/path.relative_to('.local/corrective-baseline/docs/evidence')
        assert original.read_bytes()==path.read_bytes(), 'Historical evidence changed: '+str(original)
print('Original evidence files unchanged; no historical test output replaced.')
print('Reviewed changes: only Phase 1 transaction, CLI, tests, TCP healthcheck and documentation.')
```
