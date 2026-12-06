# DBResilience — PostgreSQL reliability lab

[![CI](https://github.com/Alexisvop/DBResilience/actions/workflows/ci.yml/badge.svg)](https://github.com/Alexisvop/DBResilience/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A local PostgreSQL 18.6 lab that tests, on purely synthetic financial data, what happens to
money transfers when things go wrong: concurrent writes, crashes, restores to a point in time
and the loss of a primary server. Every verdict comes from a recorded run with hashed
evidence; what was not measured is marked **NOT VERIFIED** or **Not measured**.

**Portfolio site:** <https://dbresilience.pages.dev> (English and Spanish) presents the 17
scenarios, their verdicts and a step-by-step recovery replay, linking to the evidence here.

## In plain words

Picture a corner shop that keeps its accounts in a notebook, using play money. This project
tests that notebook against everything that can go wrong, and keeps a receipt for every
result.

1. **Charging correctly (transactions).** Moving $100 from Ana to Beto subtracts on one side
   and adds on the other, or nothing happens at all; it is never left halfway. If the same
   ticket is paid twice by mistake, it is charged once. With two cashiers working at the
   same time, the till still balances.
2. **The power cut (WAL and crashes).** Before writing anything in the notebook, the shopkeeper
   jots it in a scratch pad. If the lights go out mid-entry, they read the pad and finish
   what was pending. We pulled the plug on purpose: no confirmed sale was lost.
3. **Photocopies and a time machine (backup and PITR).** Every night the notebook is
   photocopied and the scratch pads are kept aside. If someone tears out pages at 3:05, the
   notebook can be rebuilt exactly as it was at 3:00. If a scratch-pad page is missing, the
   system says it cannot, instead of pretending it worked.
4. **The second till (replication and failover).** A second cashier copies every entry live.
   If the first one faints, the second takes over, but only after making sure the first has
   really stopped, so there are never two notebooks telling different stories. In the test,
   none of 140 confirmed sales was lost.
5. **Receipts and a shop window (quality and showcase).** Every claim keeps a tamper-evident
   receipt, anything not proven says "not verified", and the
   [portfolio site](https://dbresilience.pages.dev) is the window where anyone can check them.

The point: it is not enough to say a system is reliable. You break it on purpose, under
control, and keep proof of how it recovered.

## What it demonstrates

| Phase | Question | Scenarios | Verdict |
| --- | --- | --- | --- |
| 1 — Transactions | Do transfers keep the ledger exact under concurrency and retries? | TX-01–TX-05 | PASS |
| 2 — WAL and crashes | Does every acknowledged transfer survive a server kill? | WAL-01, CR-01 | PASS |
| | | CR-02, CR-03 | PASS WITH LIMITATIONS |
| | | CR-LOAD | NOT VERIFIED |
| 3 — Backup and PITR | Can pgBackRest restore the cluster, and to an exact point in time? | BK-01, PITR-01, PITR-02, ARCH-FAIL | PASS (one run each) |
| 4 — Replication and failover | Can a standby take over without two primaries? | REPL-01, REPL-03 | PASS (one run each) |
| | | REPL-02 | PASS WITH LIMITATIONS |

Headline observations, each from one run on one host (observations, not benchmarks):

- **BK-01:** full restore to a validated, integrity-checked cluster in 9.63 s.
- **PITR-01:** the restore point kept the transfers made before it and excluded the 5
  acknowledged transfers made after it, as designed.
- **REPL-02:** after killing the primary under load, fenced failover lost 0 of 140
  acknowledged transfers; RTO 4.86 s, controller-driven and excluding failure detection.

The reason for each verdict and every recorded run, failed attempts included, are in
[`results/results.json`](results/results.json) and the [experiment catalog](docs/experiments.md).

## How it works

- **PostgreSQL provides the guarantees, Python checks them.** PostgreSQL supplies ACID,
  WAL, archiving and replication. The Python package [`src/dbresilience`](src/dbresilience)
  validates transfers (exact `BIGINT` cents, idempotency by UUID, ledger invariants), runs
  the experiments and verifies integrity afterwards.
- **One isolated lab per phase.** Each is its own Docker Compose project with its own
  volumes, labels and loopback-only ports:

  | Phase | Compose project | File | Driver |
  | --- | --- | --- | --- |
  | 1 | `dbresilience_lab` | `compose.yaml` | `dbresilience` CLI, pytest |
  | 2 | `dbresilience_phase2_crash` | `compose.phase2.yaml` | crash harness ([guide](docs/wal-and-crash-recovery.md)) |
  | 3 | `dbresilience_pitr` | `compose.pitr.yaml` | `scripts/run_pitr.py` ([guide](docs/backup-and-pitr.md)) |
  | 4 | `dbresilience_repl` | `compose.repl.yaml` | `scripts/run_repl.py` ([guide](docs/replication-and-failover.md)) |

- **Safe by default.** The controllers only print their plan unless run with
  `--execute --confirm <project>`. Before acting they check the real containers and
  volumes, restore only into empty targets and never delete backups. They refuse to promote
  a standby while the old primary is still running or reachable.
- **Evidence you can recheck.** `scripts/build_results.py` rebuilds the results from the
  committed evidence and validates them against [`results/schema.json`](results/schema.json);
  CI fails if they drift. Passwords are generated locally into ignored files and never
  committed.

## Quick start

Requires Linux x86_64, Docker with the Compose plugin and CPython 3.14 (the validated
runtime). From the repository root:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python scripts/setup_env.py          # private .env with generated passwords
docker compose --project-name dbresilience_lab --file compose.yaml up --detach --wait --wait-timeout 90
bash scripts/run_phase1_demo.sh                # seed, a transfer, its idempotent replay, integrity check
```

Checks that need no database (the same ones CI runs):

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/pytest tests/unit
.venv/bin/python scripts/build_results.py --check
```

[Running the Phase 1 lab](docs/local-lab.md) covers integration tests, the CLI, exit codes,
uncertain-COMMIT handling and safe shutdown. The PITR and replication experiments are run
step by step from [backup and PITR](docs/backup-and-pitr.md) and
[replication and failover](docs/replication-and-failover.md).

## Repository layout

```text
src/dbresilience/   transfers, integrity checks, crash, PITR and replication controllers
scripts/            CLIs: run_pitr.py, run_repl.py, build_results.py, setup_env.py, ...
tests/              unit tests (run in CI) and opt-in integration and crash tests
infra/, sql/        container images, PostgreSQL and pgBackRest config, schema
compose*.yaml       one Compose project per lab
results/            normalized verdicts and runs, with their JSON schema
docs/               guides, experiment catalog, limitations and committed evidence
portfolio/          static Vite + React + TypeScript site deployed on Cloudflare Pages
```

## Documentation

- [Documentation map](docs/README.md): current guides and historical reports.
- [Architecture](docs/architecture.md), [transaction model](docs/transaction-model.md),
  [WAL and crash recovery](docs/wal-and-crash-recovery.md),
  [backup and PITR](docs/backup-and-pitr.md),
  [replication and failover](docs/replication-and-failover.md).
- [Testing](docs/testing.md), [security and safety](docs/security-and-safety.md),
  [technical specification](docs/technical-specification.md),
  [engineering log](docs/engineering-log.md).
- [Evidence](docs/evidence): measured outputs. Sanitized derivatives are labeled in
  [evidence provenance](docs/evidence/sanitized/README.md).

## Limitations

This is a trusted local lab with synthetic data, not a production system. Each Phase 3 and 4
scenario ran once on one host. Physical power loss, off-host disaster recovery, real network
partitions, old-primary reintegration (`pg_rewind`) and a lost server-to-driver COMMIT
acknowledgement are not covered. The full list is in [limitations](docs/limitations.md).

## Status

All five phases were completed on 2026-12-05: transactions, WAL and crashes, backup and
PITR, replication and failover, and quality and showcase (CI with gitleaks, normalized
results, the portfolio site and the MIT license). Every push to `main` rebuilds
<https://dbresilience.pages.dev>.

Phase 3 started with a gated controller (signed permits, TTY challenges, multiple gates)
that proved disproportionate for a local synthetic lab and stalled the backup work. The
current controllers replaced it, keeping the same safety requirements without that
ceremony; its reports are in the [Phase 3 archive](docs/archive/phase3/README.md).

This public repository starts from a single snapshot of the private development history.
Commit hashes and the tag `phase3-gated-controller` cited in the documents refer to that
history; the hashed evidence files are unchanged.

## License

[MIT](LICENSE). All data in this repository is synthetic.
