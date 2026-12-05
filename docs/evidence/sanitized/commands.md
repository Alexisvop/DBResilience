> Sanitized historical derivative S01; not unmodified raw execution output. Original input: docs/evidence/commands.md. See the provenance catalog in docs/evidence/sanitized/. Personal paths are project-relative or <USER_HOME>; unrelated resources/ports use stable placeholders. Commands assume the project root; statuses, timestamps, counts, lab identities and money are preserved.

# Commands executed and reproducible entry points

All project operations ran from `.` using Bash.
Docker, socket/network tests and PyPI metadata/download commands required sandbox escalation;
no OS package install or service/group changes were executed. Shell return codes masked by
display commands are not used as test evidence; the raw pytest summaries identify failures.

## Initial audit (before implementation)

```bash
pwd
git status --short
rg --files --hidden -g '!\.git/**' -g 'AGENTS.md' -g 'PROJECT_SPEC.md'
cat PROJECT_SPEC.md
wc -l PROJECT_SPEC.md
sed -n '1,220p' PROJECT_SPEC.md
sed -n '221,440p' PROJECT_SPEC.md
sed -n '441,624p' PROJECT_SPEC.md
ls -la
ls -la .git .agents
sha256sum PROJECT_SPEC.md
cat /etc/os-release
uname -a
bash --version | head -n 1
printf '%s\n' "$SHELL"
python --version
python3 --version
python -m pip --version
python -m venv --help
python -m ensurepip --version
command -v uv
docker --version
docker compose version
git --version
psql --version
codex --version
docker info --format '{{json .ServerVersion}}'
docker ps -a --format '{{.Names}}\t{{.Image}}\t{{.Ports}}\t{{.Status}}'
docker volume ls
docker compose ls
docker image ls postgres --digests
ss -ltn
df -h .
free -h
id
pacman -Q python docker docker-compose git python-pip postgresql-libs
```

A file-name discovery command also searched parent directories for AGENTS.md. It returned
paths in neighboring projects; their files were not read or imported. Subsequent work
remained inside DBResilience. The bundled ponytail SKILL.md was read as required tooling guidance.

## Image and dependencies

```bash
docker manifest inspect postgres:18-bookworm
docker pull postgres:18.6-bookworm
docker image inspect postgres:18.6-bookworm --format '{{json .RepoDigests}} {{json .Config.Env}} {{json .Config.Volumes}} {{.Architecture}}'
python -m venv .venv
.venv/bin/python -m pip --version
.venv/bin/python -m pip download --only-binary=:all: --dest .local/wheels 'psycopg[binary]==3.3.6' 'pytest==9.1.1' 'ruff==0.17.2' 'setuptools==84.2.1'
.venv/bin/python -m pip install --no-index --find-links=.local/wheels --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation --no-index -e .
python scripts/setup_env.py
```

Python standard-library snippets queried `https://pypi.org/pypi/{package}/json` for versions,
inspected wheel zip paths/METADATA/entry points and wrote the hash lock before installation.
No downloaded Python installer or source distribution was executed directly.

## Startup, diagnosis and correction

```bash
docker compose --project-name dbresilience_lab --file compose.yaml config --quiet
docker compose --project-name dbresilience_lab --file compose.yaml up --detach --wait --wait-timeout 90
.venv/bin/pytest tests/unit -v > docs/evidence/unit-initial.txt 2>&1
DBR_INTEGRATION=1 .venv/bin/pytest tests/integration -m 'not restart' -v -s > docs/evidence/integration-initial.txt 2>&1
docker compose --project-name dbresilience_lab --file compose.yaml ps
docker port dbresilience_lab-postgres-1
docker inspect dbresilience_lab-postgres-1 --format '{{json .NetworkSettings.Networks}} {{json .State.Health.Status}}'
docker compose --project-name dbresilience_lab --file compose.yaml logs --no-color --tail 35
docker compose --project-name dbresilience_lab --file compose.yaml down --timeout -1
docker compose --project-name dbresilience_lab --file compose.yaml up --detach --wait --wait-timeout 90
.venv/bin/pytest tests/unit -v > docs/evidence/unit-run2.txt 2>&1
DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s > docs/evidence/integration-run2.txt 2>&1
```

Before down/up, a Python snippet verified the container with `assert_container`, generated
a random replacement application password and passed ALTER ROLE to authenticated psql
through `docker exec -i` stdin. It captured output without displaying SQL/passwords and
atomically replaced `.env` with mode 0600. The failed log was sanitized locally; generated
secret values and password-bearing SQL are deliberately not reproduced here.

Lint corrections used `.venv/bin/ruff check --fix src tests scripts` and
`.venv/bin/ruff format src tests scripts`. Source/doc changes used the local patch tool.

## Final audit and demo

```bash
git status --short
git diff --stat
git rev-parse --is-inside-work-tree
ls -ld .git
bash scripts/check_environment.sh > docs/evidence/environment.txt 2>&1
bash scripts/run_phase1_demo.sh > docs/evidence/cli-demo.txt 2>&1
```

The scripts contain their exact underlying commands. Final expanded tests, runtime and
security evidence are linked from the Phase 1 completion report.

```bash
.venv/bin/ruff check src tests scripts > docs/evidence/lint-final.txt 2>&1
.venv/bin/ruff format --check src tests scripts >> docs/evidence/lint-final.txt 2>&1
.venv/bin/pytest tests/unit -v > docs/evidence/unit-final.txt 2>&1
DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s > docs/evidence/integration-final.txt 2>&1
.venv/bin/python scripts/inspect_runtime.py > docs/evidence/runtime-final.json
.venv/bin/dbresilience inspect-transfer 11111111-1111-4111-8111-111111111111 > docs/evidence/persisted-demo-transfer.json
.venv/bin/dbresilience verify-integrity > docs/evidence/integrity-final.json
docker compose --project-name dbresilience_lab --file compose.yaml logs --no-color --tail 100 > docs/evidence/postgres-normal-restart.txt
bash scripts/check_environment.sh > docs/evidence/environment-final.txt 2>&1
.venv/bin/python scripts/check_secrets.py > docs/evidence/security-final.txt
.venv/bin/ruff check src tests scripts > docs/evidence/quality-final.txt 2>&1
.venv/bin/ruff format --check src tests scripts >> docs/evidence/quality-final.txt 2>&1
bash -n scripts/check_environment.sh scripts/run_phase1_demo.sh infra/postgres/001-bootstrap.sh
sha256sum PROJECT_SPEC.md
```

A read-only Python comparison parsed the original demo result and the persisted result,
removed the response-only `replayed` field, asserted complete equality, and wrote
`application-persistence.json`. File inventory and checksum generation use only local
filesystem reads and do not inspect private configuration contents in output.
