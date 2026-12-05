# Running the Phase 1 lab

Detailed setup, CLI and test reference for the Phase 1 lab (`dbresilience_lab`). The
[README](../README.md#quick-start) has the short version. Run every command from the
repository root.

## Prerequisites

Arch Linux, Bash, Docker Engine and the `docker compose` plugin interface.
The specification and package metadata target Python 3.12+; the reproducible setup below
requires **CPython 3.14 on Linux x86_64**, the runtime actually validated here.
Phases 1–3 were measured with Python 3.14.8, Docker 29.9.2 and Compose 5.6.1; on 2026-12-05 the
host reports Python 3.14.10 and Docker 29.10.1 (unit suite only re-run). The hash lock
targets **Linux x86_64 / CPython 3.14**; other Python versions are not tested.
The Phase 1 estimate is approximately 1 GiB of disk for the image/environment and 512 MiB
of memory for PostgreSQL, plus its database volume. The PITR controller refuses a restore
with less than 2 GiB free for Docker data. Measurements do not reserve capacity or cap WAL
growth.

The Docker daemon must already be accessible. No host packages, services or group
memberships are changed by project scripts. Docker group access effectively grants
root-level control over the host. See [security and safety](security-and-safety.md).

## Setup

These commands provision a Phase 1 lab after resource checks and operator approval. Keep
all existing labs and volumes intact; never reuse another project's volume as a fresh lab.

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python scripts/setup_env.py
docker compose --project-name dbresilience_lab --file compose.yaml config --quiet
docker compose --project-name dbresilience_lab --file compose.yaml up --detach --wait --wait-timeout 90
.venv/bin/dbresilience seed
```

The environment generator creates `.env` with mode `0600` and refuses to overwrite it.
It generates independent 256-bit administrative/application passwords and a lab marker.
Do not source `.env` as a shell script. Edit only `DBR_PORT` if 55432 is already occupied;
the application always connects to `127.0.0.1`. Never print expanded Compose configuration.
Use `config --quiet` to validate it without displaying secrets.
`DBR_PROJECT` defaults to `dbresilience_lab`, including for existing `.env` files that omit
it. `DBR_ENV_FILE` selects another private configuration for Python commands. Internal
Compose safety commands use that same file and explicit project name. See the
[fresh installation procedure](fresh-install.md) to create a separate cluster while
preserving the original. Do not reuse an existing project's volume as a fresh installation.

The first startup creates `dbresilience` and the separate `dbresilience_test` database.
Schema initialization runs only against an empty named volume. Changing `.env`
passwords alone does not rotate credentials in an existing cluster.
Never delete a volume to repair initialization; inspect the failure first.
The healthcheck probes TCP `127.0.0.1:5432` inside the container. Each application connection
also authenticates and checks the lab marker; a healthy port alone is not schema readiness.

`requirements.lock` is not a portable Python 3.12/3.13 lock: its psycopg binary wheel is
CPython 3.14-specific, and Python 3.12 additionally needs psycopg's conditional
`typing-extensions` dependency. Those runtimes are unverified, not claimed compatible by
the measured results. No dependency upgrades are required for the corrective changes.

## CLI examples

```bash
.venv/bin/dbresilience balances
.venv/bin/dbresilience transfer 1 2 12345 11111111-1111-4111-8111-111111111111
.venv/bin/dbresilience inspect-transfer 11111111-1111-4111-8111-111111111111
.venv/bin/dbresilience verify-integrity
bash scripts/run_phase1_demo.sh
```

Seeding creates ten accounts, IDs 1–10, each initially holding 100000 synthetic cents.
Repeating seed inserts only missing accounts; it does not reset existing balances or
erase transfers. The demo UUID is fixed, so repeating the demo replays its transfer.
On a fresh seed its source/destination balances become 87655 and 112345. Amounts and
account IDs must be integers; all money uses exact `BIGINT` cents.

JSON goes to stdout on success and stderr on failure. Exit codes: `0` successful command,
`1` failed integrity check, `2` rejected input/configuration (also argparse errors),
`3` uncertain COMMIT, `4` transaction aborted/rolled back, `5` database operation failed.
`confirmed_at` is the transaction start timestamp, not a measured commit acknowledgement time.

If COMMIT acknowledgement is lost, keep the UUID and original parameters. Query it with
`inspect-transfer`; a confirmed matching record proves the transfer was committed.
`not_observed` is an observation, not proof of rollback: an earlier transaction may still
be running. Retry **the same UUID and parameters** to serialize with it and reconcile.
Never issue a replacement UUID to compensate for an uncertain result.
SQLSTATE `40003`, `08007`, connection loss, and Ctrl-C during COMMIT produce exit code `3`
with the original `transfer_id`. Ctrl-C before COMMIT requests rollback and propagates the
interrupt. The application never automatically retries an uncertain transfer.

## Tests and safe shutdown

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/ruff format --check src tests scripts
.venv/bin/pytest tests/unit -v
DBR_INTEGRATION=1 .venv/bin/pytest tests/integration -m 'not restart' -v -s
DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s
.venv/bin/python scripts/check_secrets.py
.venv/bin/python scripts/build_results.py --check
gitleaks git . --redact          # also run in CI; reviewed false positives in .gitleaksignore
docker compose --project-name dbresilience_lab --file compose.yaml stop --timeout -1 postgres
docker compose --project-name dbresilience_lab --file compose.yaml up --detach --wait --wait-timeout 90
```

Integration tests require the expected container labels, pinned image, private lab marker,
database name, volume and port. They reset only the three synthetic tables in
`dbresilience_test`. Restart tests briefly interrupt both lab databases because they
share the same PostgreSQL process. Without the explicit flags, integration/restart tests
are skipped and are not counted as passes. Run one integration suite at a time.
An opted-out restart test is skipped before requesting any database fixture. Other selected
integration tests still reset their test data; omitting restart does not make the entire suite
read-only. Review and authorize those effects before execution.

Stopping uses an unlimited graceful timeout to avoid forced termination. It retains
`dbresilience_lab_pgdata`, mounted at `/var/lib/postgresql`; actual PGDATA is
`/var/lib/postgresql/18/docker`. The official PostgreSQL 18 layout is documented
[upstream](https://hub.docker.com/_/postgres).
