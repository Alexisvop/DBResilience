# Phase 2 command inventory

Commands ran from the project root with the existing virtual environment. No packages were installed.
This is an execution inventory, not an unattended script: crash commands require separate
authorization for the exact target and cycle count. Each linked output retains its exit status.

## Recorded executions

### unit-first-5afad612-d1d1-48c4-a02c-4425fbc1000c

UTC: `2026-10-25T02:27:08.522634+00:00`; exit code: `0`.

```bash
.venv/bin/pytest tests/unit -q
```

[Full output](commands/unit-first-5afad612-d1d1-48c4-a02c-4425fbc1000c/output.txt) · [Metadata](commands/unit-first-5afad612-d1d1-48c4-a02c-4425fbc1000c/command.json)

### ruff-first-e900f9ac-785d-4021-bc60-321f9bc904cd

UTC: `2026-10-25T02:27:13.578565+00:00`; exit code: `1`.

```bash
.venv/bin/ruff check src scripts tests
```

[Full output](commands/ruff-first-e900f9ac-785d-4021-bc60-321f9bc904cd/output.txt) · [Metadata](commands/ruff-first-e900f9ac-785d-4021-bc60-321f9bc904cd/command.json)

### ruff-guard-4eee8b48-d77a-4a8f-ab50-f73c9f238e91

UTC: `2026-10-25T02:27:25.030750+00:00`; exit code: `0`.

```bash
.venv/bin/ruff check src scripts tests
```

[Full output](commands/ruff-guard-4eee8b48-d77a-4a8f-ab50-f73c9f238e91/output.txt) · [Metadata](commands/ruff-guard-4eee8b48-d77a-4a8f-ab50-f73c9f238e91/command.json)

### bootstrap-3b70fea7-008b-47f8-b09e-bc3b4cb0d24e

UTC: `2026-10-25T02:27:27.711341+00:00`; exit code: `0`.

```bash
.venv/bin/python scripts/bootstrap_phase2.py
```

[Full output](commands/bootstrap-3b70fea7-008b-47f8-b09e-bc3b4cb0d24e/output.txt) · [Metadata](commands/bootstrap-3b70fea7-008b-47f8-b09e-bc3b4cb0d24e/command.json)

### wal-inspection-e29d5270-9872-4075-bd7c-0e5178eb8325

UTC: `2026-10-25T02:29:01.864528+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments inspect
```

[Full output](commands/wal-inspection-e29d5270-9872-4075-bd7c-0e5178eb8325/output.txt) · [Metadata](commands/wal-inspection-e29d5270-9872-4075-bd7c-0e5178eb8325/command.json)

### phase1-regression-d8240759-ea05-48d1-a619-afe390980856

UTC: `2026-10-25T02:29:43.639494+00:00`; exit code: `0`.

```bash
env DBR_ENV_FILE=.local/phase2/.env DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v
```

[Full output](commands/phase1-regression-d8240759-ea05-48d1-a619-afe390980856/output.txt) · [Metadata](commands/phase1-regression-d8240759-ea05-48d1-a619-afe390980856/command.json)

### unit-phase2-c4937962-b829-4653-9efd-8d5770bd68b9

UTC: `2026-10-25T02:29:44.934149+00:00`; exit code: `0`.

```bash
.venv/bin/pytest tests/unit tests/crash -q
```

[Full output](commands/unit-phase2-c4937962-b829-4653-9efd-8d5770bd68b9/output.txt) · [Metadata](commands/unit-phase2-c4937962-b829-4653-9efd-8d5770bd68b9/command.json)

### wal-scenario-9356c3f9-dae8-4111-bd9e-e43db8189ecb

UTC: `2026-10-25T02:29:56.524589+00:00`; exit code: `1`.

```bash
.venv/bin/python -m dbresilience.experiments WAL-01
```

[Full output](commands/wal-scenario-9356c3f9-dae8-4111-bd9e-e43db8189ecb/output.txt) · [Metadata](commands/wal-scenario-9356c3f9-dae8-4111-bd9e-e43db8189ecb/command.json)

### wal-scenario-retry-a3f5bf11-1bcd-4255-bbd4-f23b57a6a014

UTC: `2026-10-25T02:30:08.507495+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments WAL-01
```

[Full output](commands/wal-scenario-retry-a3f5bf11-1bcd-4255-bbd4-f23b57a6a014/output.txt) · [Metadata](commands/wal-scenario-retry-a3f5bf11-1bcd-4255-bbd4-f23b57a6a014/command.json)

### client-abort-ed16460e-0e17-41c9-be11-86a2a09a9192

UTC: `2026-10-25T02:30:19.820538+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments CR-01
```

[Full output](commands/client-abort-ed16460e-0e17-41c9-be11-86a2a09a9192/output.txt) · [Metadata](commands/client-abort-ed16460e-0e17-41c9-be11-86a2a09a9192/command.json)

### caller-uncertainty-7a99f496-d206-42ac-992e-fbad60060dea

UTC: `2026-10-25T02:30:46.278595+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments CR-03
```

[Full output](commands/caller-uncertainty-7a99f496-d206-42ac-992e-fbad60060dea/output.txt) · [Metadata](commands/caller-uncertainty-7a99f496-d206-42ac-992e-fbad60060dea/command.json)

### fault-dry-run-1b0511ab-3843-425b-8d5f-184f09a72056

UTC: `2026-10-25T02:31:15.016532+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments dry-run
```

[Full output](commands/fault-dry-run-1b0511ab-3843-425b-8d5f-184f09a72056/output.txt) · [Metadata](commands/fault-dry-run-1b0511ab-3843-425b-8d5f-184f09a72056/command.json)

### unit-precrash-48b0bc8a-a551-414e-b482-8208cc0f8643

UTC: `2026-10-25T02:31:15.692950+00:00`; exit code: `0`.

```bash
.venv/bin/pytest tests/unit tests/crash tests/phase2 -q
```

[Full output](commands/unit-precrash-48b0bc8a-a551-414e-b482-8208cc0f8643/output.txt) · [Metadata](commands/unit-precrash-48b0bc8a-a551-414e-b482-8208cc0f8643/command.json)

### observations-regression-b9feb19b-6c64-4700-8136-a4ccbda63db6

UTC: `2026-10-25T02:31:25.132021+00:00`; exit code: `0`.

```bash
env DBR_ENV_FILE=.local/phase2/.env DBR_PHASE2_TESTS=1 .venv/bin/pytest tests/phase2 -v
```

[Full output](commands/observations-regression-b9feb19b-6c64-4700-8136-a4ccbda63db6/output.txt) · [Metadata](commands/observations-regression-b9feb19b-6c64-4700-8136-a4ccbda63db6/command.json)

### approval-target-f13a4bac-4911-46df-b6b2-5fbc77544289

UTC: `2026-10-25T02:31:36.491793+00:00`; exit code: `0`.

```bash
.venv/bin/python -m dbresilience.experiments dry-run
```

[Full output](commands/approval-target-f13a4bac-4911-46df-b6b2-5fbc77544289/output.txt) · [Metadata](commands/approval-target-f13a4bac-4911-46df-b6b2-5fbc77544289/command.json)

### ruff-precrash-c739eedc-e29b-4818-a05f-d2bec98203bd

UTC: `2026-10-25T02:32:42.467011+00:00`; exit code: `1`.

```bash
.venv/bin/ruff check src scripts tests
```

[Full output](commands/ruff-precrash-c739eedc-e29b-4818-a05f-d2bec98203bd/output.txt) · [Metadata](commands/ruff-precrash-c739eedc-e29b-4818-a05f-d2bec98203bd/command.json)

### protected-precrash-4e587ce1-8dcb-4287-a1ac-595283e8aef7

UTC: `2026-10-25T02:32:44.258061+00:00`; exit code: `0`.

```bash
.venv/bin/python scripts/verify_phase2_preservation.py
```

[Full output](commands/protected-precrash-4e587ce1-8dcb-4287-a1ac-595283e8aef7/output.txt) · [Metadata](commands/protected-precrash-4e587ce1-8dcb-4287-a1ac-595283e8aef7/command.json)

### ruff-corrected-e72b7286-46b9-420b-b9b0-8f64511d17cf

UTC: `2026-10-25T02:33:50.385817+00:00`; exit code: `0`.

```bash
.venv/bin/ruff check src scripts tests
```

[Full output](commands/ruff-corrected-e72b7286-46b9-420b-b9b0-8f64511d17cf/output.txt) · [Metadata](commands/ruff-corrected-e72b7286-46b9-420b-b9b0-8f64511d17cf/command.json)

### authorized-crash-cycles-c33d1fd1-9dff-4b09-949d-af8900a42247

UTC: `2026-10-25T02:33:52.947926+00:00`; exit code: `0`.

```bash
env DBR_ENV_FILE=.local/phase2/.env DBR_CRASH_TESTS=1 DBR_CRASH_CONTAINER_ID=f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851 DBR_CRASH_CLUSTER_ID=7700426461194825772 .venv/bin/pytest tests/crash -v -s -x
```

[Full output](commands/authorized-crash-cycles-c33d1fd1-9dff-4b09-949d-af8900a42247/output.txt) · [Metadata](commands/authorized-crash-cycles-c33d1fd1-9dff-4b09-949d-af8900a42247/command.json)

### preservation-final-d6dc3bcd-03e0-4334-918c-611b19ecc535

UTC: `2026-10-25T02:35:54.033938+00:00`; exit code: `0`.

```bash
.venv/bin/python scripts/verify_phase2_preservation.py
```

[Full output](commands/preservation-final-d6dc3bcd-03e0-4334-918c-611b19ecc535/output.txt) · [Metadata](commands/preservation-final-d6dc3bcd-03e0-4334-918c-611b19ecc535/command.json)

### format-final-08e005ce-5446-48cb-aeb9-227c6fc1a864

UTC: `2026-10-25T02:35:55.351627+00:00`; exit code: `0`.

```bash
.venv/bin/ruff format --check src tests scripts
```

[Full output](commands/format-final-08e005ce-5446-48cb-aeb9-227c6fc1a864/output.txt) · [Metadata](commands/format-final-08e005ce-5446-48cb-aeb9-227c6fc1a864/command.json)

### environment-36ed4f54-935b-4c52-b943-eab6c58bbec7

UTC: `2026-10-25T02:36:22.011734+00:00`; exit code: `0`.

```bash
.venv/bin/python -
```

[Full output](commands/environment-36ed4f54-935b-4c52-b943-eab6c58bbec7/output.txt) · [Metadata](commands/environment-36ed4f54-935b-4c52-b943-eab6c58bbec7/command.json)

### secrets-final-d38466fa-470b-40c1-8212-b4be9681de14

UTC: `2026-10-25T02:36:22.680043+00:00`; exit code: `0`.

```bash
.venv/bin/python scripts/check_secrets.py --env-file .local/fresh-phase1/.env --env-file .local/phase2/.env
```

[Full output](commands/secrets-final-d38466fa-470b-40c1-8212-b4be9681de14/output.txt) · [Metadata](commands/secrets-final-d38466fa-470b-40c1-8212-b4be9681de14/command.json)

### preservation-closure-3d45f941-598a-417a-ab4c-2fe663e3b678

UTC: `2026-10-25T06:12:19.552513+00:00`; exit code: `0`.

```bash
.venv/bin/python scripts/verify_phase2_preservation.py
```

[Full output](commands/preservation-closure-3d45f941-598a-417a-ab4c-2fe663e3b678/output.txt) · [Metadata](commands/preservation-closure-3d45f941-598a-417a-ab4c-2fe663e3b678/command.json)

## Environment probe stdin

The recorded `.venv/bin/python -` environment command received this program on stdin:

```python
import json, platform, subprocess
from importlib.metadata import version
from pathlib import Path
print(json.dumps({'python':platform.python_version(),'kernel':platform.release(),'architecture':platform.machine(),'os_release':Path('/etc/os-release').read_text(),'packages':{p:version(p) for p in ['psycopg','psycopg-binary','pytest','ruff','pip','setuptools']}}))
for command in (['git','--version'],['docker','version','--format','{{.Client.Version}} {{.Server.Version}} {{.Server.APIVersion}}'],['docker','compose','version'],['.venv/bin/python','-m','pip','check']):
 print('argv:',json.dumps(command),flush=True)
 subprocess.run(command,check=True)
```

## Additional read-only preflight and review

The initial review used `git status --short`, `git diff --cached --stat`,
`git diff --cached --check`, `git diff HEAD^ HEAD --check`, `git rev-parse HEAD origin/main`,
GitHub repository/main reads, and complete reads of the specification and implementation.
The existing documentation commit was already synchronized; no replacement commit was made.

Resource discovery used project-scoped `docker ps -a`, `docker volume ls`, `docker network ls`,
`ss -ltn`, `docker info --format "{{.DockerRootDir}}"`, pinned-image inspection, socket bind/close,
memory and filesystem capacity checks. The bootstrap script repeats these checks.
An initial protected SQL snapshot probe failed because both protected containers were stopped.
Their metadata was instead captured privately and compared by `verify_phase2_preservation.py`.
They were never started. The private metadata contains checkout paths and is not published.

Final Git review:

```bash
git status --short --untracked-files=normal
git diff --stat
git diff --check
git diff --cached --name-only
git rev-parse HEAD origin/main
git branch --show-current
git diff -- src/dbresilience/config.py src/dbresilience/database.py src/dbresilience/safety.py pyproject.toml
```

Edits used local file/patch tools and Ruff formatting of new files. Initial Ruff diagnostics
are retained. No installer, global Docker cleanup, commit or push ran. Official PostgreSQL 18
documentation was read over HTTPS, never executed. Final link/hash/privacy validation uses
read-only Git/Python checks; documentation edits do not trigger another database test run.


## Closing checks

```bash
.venv/bin/ruff check src scripts tests
.venv/bin/ruff format --check src scripts tests
bash -n infra/postgres/phase2-bootstrap.sh
sha256sum --check --quiet docs/evidence/sanitized/derivatives.sha256
sha256sum --check --quiet docs/evidence/phase2/public-files.sha256
git diff --check
git diff --cached --name-only
```

An inline read-only Python audit enumerated `git ls-files` and
`git ls-files --others --exclude-standard`, checked repository containment/no symlinks,
local Markdown targets, known secrets and personal-path/private-key/token patterns, and
compared each per-run and raw/public capture SHA-256. Its results are in
[validation.json](validation.json). Current public hashes were generated only after
completion of the documentation; historical manifests and experiment files were untouched.
