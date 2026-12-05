# Fresh PostgreSQL installation without changing the existing lab

This procedure starts an independent Phase 1 PostgreSQL cluster with its own Compose project,
volume, network, host port, passwords and database marker. Existing resources are retained.

> On 2026-12-05, by operator decision, the validated `dbresilience_fresh_phase1_20261024`
> container, volume and network were removed. Its evidence stays in
> [the reproducibility report](phase1-reproducibility-report.md). Following this procedure
> creates the resources again.
It validates a clean PostgreSQL installation using the existing verified Python environment;
it does not claim a clean-host Python package installation. The normal first-install steps
for a machine without any lab are in README.md. The parallel validator below intentionally
requires the protected original lab to be available for before/after read-only comparisons.

## Runtime and prerequisites

The package declares Python >=3.12. The measured runtime and hash lock are **CPython 3.14.8
on Linux x86_64**. Python 3.12/3.13 installation and execution remain unverified. Python 3.12
requires psycopg's conditional typing-extensions dependency, absent from this lock.
Use Docker Engine and its Compose plugin with daemon access already configured.

If the project environment has not been installed, inspect the pinned wheels before installation
and approve dependency installation as required by the execution environment. These are the
documented setup commands; they were not repeated during the PostgreSQL bootstrap validation:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
```

The original `dbresilience_lab` must be healthy, using its existing `.env`. Do not change
its credentials, run Compose up against it, or remove its volume. Two configured PostgreSQL
containers have separate 512 MiB memory limits; check current host capacity before starting.

## Select an unused identity and create private configuration

Run from the DBResilience project root. The example identity below already exists after this
recorded validation: choose a different unused project, port, private path and evidence path
for another clean run. Never delete the existing instance just to make the example reusable.

```bash
.venv/bin/python scripts/setup_env.py \
  --env-file .local/fresh-phase1/.env \
  --project dbresilience_fresh_phase1_20261024 \
  --port 55433
```

The generator validates the project/port, creates independent 256-bit secrets, uses mode 0600,
and refuses to overwrite configuration. Its destination must remain inside this repository.
`.gitignore` excludes `.local/`. Project names must match `dbresilience_[a-z0-9_]{1,35}`; volume
names are derived as `<project>_pgdata`. Database and role names are the same inside each
separate cluster; their passwords and installation marker differ.

## Run guarded clean bootstrap and persistence validation

```bash
.venv/bin/python scripts/validate_fresh_install.py \
  --env-file .local/fresh-phase1/.env \
  --evidence-dir docs/evidence/fresh-phase1-20261024/bootstrap
```

The validator refuses the original project/port, reused credentials or markers, an existing
project/container/volume/network, an occupied port, or a rendered configuration that changes
the expected image, data mount, bootstrap binds or endpoint. Checks fail before Compose up.
All commands and full sanitized output are retained in the new evidence directory, which
must not already exist. The volume must be absent, not merely empty-looking.

The rendered volume is `dbresilience_fresh_phase1_20261024_pgdata`, mounted at
`/var/lib/postgresql`. Initialization runs only on this new volume. PGDATA is
`/var/lib/postgresql/18/docker`. Image:
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
The validator requires this image locally; it does not download or execute an installer.

The validator starts only the new service, waits for TCP health, verifies authenticated
database identity and restricted application privileges, and proves the cluster identifier
differs from the original. It checks empty account/transfer/ledger tables, seeds 10 accounts,
performs and replays one transfer, rejects insufficient funds, checks exact balances and ledger,
and performs a normal stop/start. Complete snapshots must match after restart. The original
container, start timestamp, restart count and both database snapshots must remain identical.

The internal Compose operations are equivalent to:

```bash
docker compose --project-name dbresilience_fresh_phase1_20261024 \
  --env-file .local/fresh-phase1/.env --file compose.yaml \
  up --detach --no-recreate --no-deps --wait --wait-timeout 90 postgres
docker compose --project-name dbresilience_fresh_phase1_20261024 \
  --env-file .local/fresh-phase1/.env --file compose.yaml \
  stop --timeout -1 postgres
docker compose --project-name dbresilience_fresh_phase1_20261024 \
  --env-file .local/fresh-phase1/.env --file compose.yaml \
  up --detach --no-recreate --no-deps --wait --wait-timeout 90 postgres
```

Use the validator for initial creation so the identity and absence checks run first. For later
manual lifecycle operations, verify `assert_container(Config.load(private_path))` beforehand.
Never substitute the original project's name or omit the private environment file. Do not
print expanded Compose environment arrays or source a private file as shell code.

## Operate the selected installation

Python commands use `DBR_ENV_FILE`; Compose commands use `--env-file` plus `--project-name`.
Set the file explicitly on each command to avoid changing a shell's default target:

```bash
DBR_ENV_FILE=.local/fresh-phase1/.env .venv/bin/dbresilience balances
DBR_ENV_FILE=.local/fresh-phase1/.env .venv/bin/dbresilience inspect-transfer \
  44444444-4444-4444-8444-444444444444
DBR_ENV_FILE=.local/fresh-phase1/.env .venv/bin/dbresilience verify-integrity
.venv/bin/python scripts/check_secrets.py --env-file .local/fresh-phase1/.env
```

The default remains `.env` / `dbresilience_lab` / port 55432. Connections always use numeric
loopback and verify project, phase, private marker and actual database. Resource checks verify
Compose project/service/scope, pinned image, loopback port, volume mount and volume labels.
Changing a project name in an existing private file does not migrate an existing cluster;
its stored marker will differ and connection must fail closed.

## Integration regression on the independent installation

The identity change touches connection verification, so the full integration suite was run
against the independent cluster's `dbresilience_test`, after bootstrap validation:

```bash
DBR_ENV_FILE=.local/fresh-phase1/.env DBR_INTEGRATION=1 DBR_RESTART=1 \
  .venv/bin/pytest tests/integration -v -s -p no:cacheprovider
```

This replaces only the new test database's synthetic tables and normally restarts only the
selected independent container. The new application database and both original databases
are compared afterward. Without restart authorization, omit DBR_RESTART; its test is skipped
before database fixtures. No skipped test counts as passed. Run one suite per installation
at a time. The legacy `COMPOSE` constant refers to the
original lab; independent lifecycle operations use `compose_command(config)` instead.

The procedure retains both labs and volumes. There is no automatic cleanup, volume
deletion, original-lab restart, Git initialization or later-phase experiment in this procedure.
