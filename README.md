# DBResilience — PostgreSQL reliability lab

A local PostgreSQL 18.6 reliability lab with exclusively synthetic financial data. It
demonstrates and measures four things:

- transactional correctness (Phase 1);
- WAL and crash consistency (Phase 2);
- physical backup and point-in-time recovery with pgBackRest (Phase 3);
- streaming replication with fenced manual failover (Phase 4).

**Portfolio site:** <https://dbresilience.pages.dev> (English and Spanish). It shows every
scenario's verdict with links to its evidence in this repository.

PostgreSQL supplies ACID and WAL. Python supplies transfer validation, idempotency, the
experiment controllers and integrity checks. Every published number comes from a
recorded run, and anything unmeasured is marked **Not measured** or **NOT VERIFIED**. The
[technical specification](docs/technical-specification.md) defines the scope.

## Status

| Phase | Status and evidence |
| --- | --- |
| 1 — Infrastructure and transactions | Implemented: synthetic transfers, idempotency, ledger invariants, concurrency and normal restart. See the [reproducibility report](docs/phase1-reproducibility-report.md). |
| 2 — WAL and crash consistency | Implemented with bounded experimental evidence. The corrected crash/recovery path, sustained load at failure and a fresh corrected Phase 2 bootstrap remain NOT VERIFIED. See the [closure](docs/phase2-closure.md) and [audit remediation](docs/phase2-audit-remediation.md). |
| 3 — Backup and PITR | Verified once each on 2026-12-05 in `dbresilience_pitr`: real WAL archiving, full backup + `verify`, BK-01, PITR-01, PITR-02 and a visible archive failure. See [backup and PITR](docs/backup-and-pitr.md). The first, gated controller was retired (tag `phase3-gated-controller`, [archive](docs/archive/phase3/README.md)). |
| 4 — Replication and controlled failover | Verified once each on 2026-12-05 in the isolated `dbresilience_repl` lab: asynchronous streaming standby with measured byte lag (REPL-01), primary SIGKILL under load, then fencing, guarded promotion to timeline 2 and a single writer (REPL-02), and promotion refused while the primary is alive (REPL-03). See [replication and failover](docs/replication-and-failover.md) and the [evidence](docs/evidence/replication/README.md). |
| 5 — Quality and showcase | Done on 2026-12-05. CI runs unit tests, Ruff, the results check, gitleaks and the portfolio build; results are normalized in [`results/`](results/). The static portfolio in [`portfolio/`](portfolio/) is deployed on Cloudflare Pages at <https://dbresilience.pages.dev>. |

## Results

[`results/results.json`](results/results.json) lists every scenario with its current
verdict, the reason for it, and a normalized record of each recorded run: failed attempts
included, measurements with units and definitions, and the SHA-256 of each evidence file.
`scripts/build_results.py` regenerates it from [committed evidence](docs/evidence) and
validates it against [`results/schema.json`](results/schema.json); CI fails if it is out of
date. Verdicts live in [`results/catalog.json`](results/catalog.json) and match the
[experiment catalog](docs/experiments.md).

| Scenarios | Verdict |
| --- | --- |
| TX-01–TX-05, WAL-01, CR-01 | PASS |
| CR-02, CR-03 | PASS WITH LIMITATIONS |
| CR-LOAD | NOT VERIFIED (the recorded runs say passed; the closure did not accept them) |
| BK-01, PITR-01, PITR-02, ARCH-FAIL | PASS (one run each) |
| REPL-01, REPL-03 | PASS (one run each) |
| REPL-02 | PASS WITH LIMITATIONS (single run; repeatability not verified) |

Headline observations, all from one run on one host:

- **BK-01:** restore to validated integrity in 9.63 s.
- **PITR-01:** the restore point excluded the later 5 acknowledged transfers, as designed.
- **REPL-02:** fenced failover lost 0 of 140 acknowledged transfers, with an RTO of 4.86 s.
  That RTO is controller-driven and excludes failure detection.

These are observations, not benchmarks.

## Labs

Each lab is an independent Compose project with its own volumes, loopback-only ports and
labels, which the controllers validate before acting.

| Phase | Compose project | File | Ports | Driver |
| --- | --- | --- | --- | --- |
| 1 | `dbresilience_lab` | `compose.yaml` | 55432 | `dbresilience` CLI, pytest |
| 2 | `dbresilience_phase2_crash` | `compose.phase2.yaml` | 55434 | [WAL/crash guide](docs/wal-and-crash-recovery.md) |
| 3 | `dbresilience_pitr` | `compose.pitr.yaml` | 55437, 55438 | `scripts/run_pitr.py` |
| 4 | `dbresilience_repl` | `compose.repl.yaml` | 55439, 55440 | `scripts/run_repl.py` |

The controllers are dry-run by default. They execute only with
`--execute --confirm <project>`, and destructive steps are listed in their plans
(`run_pitr.py <command>` without flags prints the plan). The retired Stage C volumes
`dbresilience_phase3_pitr_*` are kept as evidence and must not be reused.

Evidence covers a local synthetic lab, not production HA, physical power loss, off-host
disaster recovery or proven loss of a PostgreSQL-to-driver COMMIT acknowledgement.
See [limitations](docs/limitations.md) and the [documentation/privacy review](docs/documentation-review.md).
See [limitations](docs/limitations.md).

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
root-level control over the host. See [security and safety](docs/security-and-safety.md).

## Phase 1 local setup (Bash, from this directory)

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
[fresh installation procedure](docs/fresh-install.md) to create a separate cluster while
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

## Evidence and documentation

Measured output is stored in [docs/evidence](docs/evidence). The first integration attempt
failed with 26 connection errors; this is retained and sanitized, not counted as success.
Public privacy derivatives are explicitly labeled in
[evidence provenance](docs/evidence/sanitized/README.md). Original captures remain local and
excluded; use the current public manifest rather than historical manifests for this checkout.
The provenance catalog records the retained inputs, transformations and public artifact hashes.
See [testing](docs/testing.md), [architecture](docs/architecture.md),
[transaction model](docs/transaction-model.md), [engineering log](docs/engineering-log.md)
and [limitations](docs/limitations.md). The isolated [WAL/crash guide](docs/wal-and-crash-recovery.md)
covers Phase 2. [Backup and PITR](docs/backup-and-pitr.md) covers Phase 3: a pgBackRest
controller (`scripts/run_pitr.py`, dry-run by default) and single-run evidence. [Replication and failover](docs/replication-and-failover.md) covers Phase 4
(`scripts/run_repl.py`). No API server, custom WAL or portfolio infrastructure is
included.
See the [Phase 1 corrective report](docs/phase1-corrective-report.md) for the audit fixes,
execution evidence, and remaining Python validation limitations.
The [fresh reproducibility report](docs/phase1-reproducibility-report.md) records a new,
independent PostgreSQL bootstrap, normal restart and proof that the original lab was unchanged.

## Documentation map

[docs/README.md](docs/README.md) separates the current guides from the historical,
checkpoint-scoped reports.

This public repository starts from a single snapshot of the private development history.
Commit hashes and the tag `phase3-gated-controller` cited in the documents refer to that
private history; the hashed evidence files under `docs/evidence/` are unchanged.

## Roadmap to completion

1. ~~**Phases 3 and 4.** Backup/PITR and replication experiments~~ (done 2026-12-05, one run
   each).
2. ~~**Phase 5.**~~ (done 2026-12-05)
   - CI with gitleaks, normalized results, the documentation map, the static
     React/TypeScript/Vite portfolio in [`portfolio/`](portfolio/) and the MIT license.
   - The public single-commit repository and removal of the validated fresh Phase 1 lab
     and of the retired Stage C container, network and image.
   - Deployment on Cloudflare Pages, connected to this repository: every push to `main`
     rebuilds <https://dbresilience.pages.dev>.

Phase 3 control simplification: the signed-permit, TTY-challenge and multi-gate controller
proved disproportionate for a local synthetic lab and stalled the backup work. The current
controllers keep the safety requirements of the specification but drop the extra
authorization ceremony:

- verified project, labels and volumes;
- separate storage and empty restore targets;
- no backup deletion;
- dry-run, and operator confirmation before destructive steps.

The retired code is preserved in the private development history, under the tag
`phase3-gated-controller`.

## License

[MIT](LICENSE). All data in this repository is synthetic.
