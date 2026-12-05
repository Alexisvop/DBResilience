# Phase 1 corrective audit report

> Historical corrective execution record. Measurements and Git limitations below describe
> that execution period. See [evidence provenance](evidence/sanitized/README.md) for public
> derivatives and the [engineering log](engineering-log.md) for subsequent changes.

Executed 2026-10-24 UTC (2026-10-23 America/Mexico_City). Scope: Phase 1 corrections.
The architecture, READ COMMITTED transaction boundary, UUID advisory locks, account lock
order, data schema, image pin and existing volume were preserved.

## Findings and disposition

### H-01 — FIXED: uncertain COMMIT classification

- Problem/root cause: the old handler treated every SQLSTATE in class 40 as a known
  rollback, including 40003 (statement completion unknown).
- Files: `src/dbresilience/transfers.py`, `tests/unit/test_errors.py`.
- Correction: only class-23 integrity violations, 40001 and 40P01 establish aborts;
  other driver errors remain uncertain. 40003, 08007, missing SQLSTATE and unknown
  class-40 values return CommitUnknown. There is no automatic retry or replacement UUID.
- Tests: explicit known-abort and unknown-state cases, one COMMIT attempt, no subsequent
  rollback for uncertainty, original UUID inspection and same-payload replay without writes.
- Evidence: corrective unit output, including named 40003/08007/40001/40P01 cases.
- Limit: driver doubles simulate errors and a stored record; no real network-interrupted
  PostgreSQL COMMIT is claimed.

### M-03 — FIXED: interrupt during COMMIT

- Problem/root cause: KeyboardInterrupt bypassed the psycopg.Error-only COMMIT handler.
- Files: `src/dbresilience/transfers.py`, `src/dbresilience/cli.py`,
  `tests/unit/test_errors.py`.
- Correction: catch KeyboardInterrupt only within the COMMIT attempt and communicate
  uncertainty with the original transfer_id and identical-payload reconciliation guidance.
- Tests: CLI exit 3 and UUID, pre-COMMIT rollback/propagation, SystemExit propagation,
  and no claimed success or rollback during uncertain COMMIT.
- Evidence: all corresponding corrective unit cases passed.
- Limit: a process that exits entirely cannot emit the normal CLI response; the caller
  must retain its UUID. No real signal/network experiment was performed.

### M-01 — FIXED: skipped restart fixture effects

- Problem/root cause: the skip occurred inside the test body, after the reset fixture.
- Files: `tests/integration/test_z_restart.py`, `tests/integration/conftest.py`,
  `tests/unit/test_restart_skip.py`.
- Correction: module skipif before fixture setup; actual database, role and endpoint
  checks before test resets, with explicit exceptions instead of a removable assertion.
- Tests: subprocess guard rejects any database fixture request; selected real restart
  test with DBR_RESTART=0 leaves both complete snapshots and container ID unchanged.
- Evidence: unit regression passed; `skipped-restart.txt` records 1 skipped, not 1 passed.
- Limit: other integration cases intentionally reset their isolated synthetic test tables.

### M-02 — FIXED: TCP healthcheck

- Problem/root cause: socket probing could accept the initialization-only temporary server.
- File: `compose.yaml`.
- Correction: `pg_isready -h 127.0.0.1 -p 5432`; existing loopback publication and volume
  unchanged. Application connections already authenticate and check the lab marker.
- Verification: rendered configuration, live container healthcheck, direct TCP readiness,
  restricted application connectivity and complete integration/restart passed.
- Evidence: `healthcheck-application.txt`, `runtime-after.json`.
- Operational effect: graceful stop and container replacement;
  existing cluster/volume reused, both pre-change snapshots unchanged afterward.
- Limit: no new-volume bootstrap was performed. A healthy port alone is not schema readiness.

### M-04 — FIXED: demonstrated transaction contention

- Problem/root cause: a barrier before connection establishment did not prove lock overlap.
- Files: `tests/integration/test_contention.py`, `tests/integration/test_transactions.py`.
- Correction/tests: hold the first application transaction after its balance, transfer and
  ledger writes. Observe the second PID blocked by that exact first PID. Same-UUID scenarios
  additionally require a pending advisory lock. Release only after observing the blocker.
- Cases: identical UUID replay; first requester rolls back and waiter commits; conflicting
  payload; opposite directions with different UUIDs; insufficient combined funds.
- Assertions: exact complete account balances, UUID/payload set, exactly two signed ledger
  entries per committed transfer, nonnegative balances and total 1000000 cents. Opposing
  eight-thread workload also checks all eight UUIDs and sixteen exact ledger entries.
- Evidence: all five CONTENTION cases passed against PostgreSQL, plus the existing TX-05
  workload and row-lock observation tests. No sleep establishes correctness.
- Limit: bounded two-requester interleavings and eight-thread workloads, not arbitrary load.

### L-01 — PARTIAL: runtime reproducibility

- Problem/root cause: metadata permits Python 3.12+, but hashes include only the CPython
  3.14 binary wheel and omit psycopg's conditional typing-extensions dependency below 3.13.
- Files: `README.md`, `pyproject.toml`, `requirements.lock`, `docs/limitations.md`.
- Correction: quickstart explicitly selects python3.14; package specification floor remains
  >=3.12. Lock limitations and missing conditional dependency are explicit. No upgrades.
- Evidence: installed metadata inspected; only `/usr/bin/python3.14` available; pip check
  and offline `--require-hashes --dry-run` resolution passed on CPython 3.14.8.
- Remaining: Python 3.12/3.13 hash locks, installations and execution NOT RUN. This report
  does not claim broader compatibility or a fresh installation from the dry-run.

## Integrity regressions and persistence

`tests/integration/test_integrity.py` runs actual verification SQL against session-local
temporary tables in the verified test DB. Independent missing debit/credit, wrong amount,
swapped accounts, conserved-total balance tampering and negative balance are detected.
Valid and near-BIGINT states are accepted, including a total larger than BIGINT_MAX.
These states do not corrupt persistent data. A real CHECK rejection and a successful
transfer ending at source zero/destination BIGINT_MAX are tested separately.

Both final databases have 10 accounts, 1 transfer, 2 ledger entries, total/initial total
1000000, zero negative accounts, zero unreconciled accounts and zero unbalanced transfers.
The application snapshot is unchanged throughout corrective work:
`81d729ddec247caf0ccb7437a2b73c7738042eee5ebdcb3b8d7ffdf5a2a1007e`.
The authorized test restart preserved the complete test snapshot:
`b7d3cbb7bad12c60ebc814a6a00356628dc4ed3d9c4f7e7de2f256d47fe8accf`.
Cluster identifier: `7700042295218901035`; volume: `dbresilience_lab_pgdata`.

## Executed validation and evidence

| Check | Actual result |
| --- | --- |
| Full unit suite | 63 passed in 0.71s; 0 failed, 0 skipped |
| Full integration suite | 42 passed in 18.72s; 0 failed, 0 skipped |
| Separate opted-out restart | 1 skipped in 0.05s; both DB snapshots/container unchanged |
| TX-01 through TX-05 | Passed, included in integration total |
| Ruff check / format check | Passed / 19 files already formatted |
| Shell syntax | Exit 0 |
| pip check / hash-locked offline dry-run | Passed; no installation performed |
| Runtime identity and integrity | Verified; application unchanged; both integrity reports OK |
| First sandbox preflight | Failed closed on Docker access; approved retry succeeded |
| Git status / diff | Unavailable: empty invalid .git; not treated as passes |

The new regression cases are included in the totals above, not counted twice. Unknown
COMMIT unit simulations are not PostgreSQL integration successes.

Exact argument arrays, UTC timestamps, exit codes and complete output filenames:
[commands.jsonl](evidence/sanitized/corrections/commands.jsonl). Readable commands and local probe
sources: [verification-commands.md](evidence/sanitized/corrections/verification-commands.md).
Full [unit output](evidence/sanitized/corrections/unit-final.txt),
[integration output](evidence/sanitized/corrections/integration-final.txt),
[skip verification](evidence/sanitized/corrections/skipped-restart.txt),
[healthcheck application](evidence/sanitized/corrections/healthcheck-application.txt), and
[final runtime](evidence/corrections/runtime-after.json) are preserved separately from
the original implementation evidence.

## Environment, security and scope

Arch Linux; kernel 7.2.11-arch1-1 x86_64; CPython 3.14.8; psycopg 3.3.6;
pytest 9.1.1; Ruff 0.17.2; Docker 29.9.2; Compose plugin 5.6.1; Git 2.56.0.
PostgreSQL 18.6 (Debian 18.6-1.pgdg12+2), image
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
PGDATA `/var/lib/postgresql/18/docker`; mount `/var/lib/postgresql`.

Container `dd402dfe6fce5d8e43662d8a93dededf6ba5d9ac5bc7587a7ddf3bceede56b87`
is healthy, publishes only 127.0.0.1:55432 and retains the existing named volume.
fsync, synchronous_commit and full_page_writes are on. Application role has no administrative
flags. Credentials were not changed, printed or installed elsewhere. The final exact-secret
scan and private-file permissions are recorded in `evidence/corrections/security-final.txt`.

The source changes add no Phase 2+ functionality, crash injection, custom WAL, backup,
replication, API, portfolio or deployment. The unchanged local requirements baseline has SHA-256
`11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615`.

## Changed files and Git

The complete non-evidence change list and a filesystem patch against the baseline taken
before corrections are in [changes.txt](evidence/corrections/changes.txt) and
[changes.patch](evidence/corrections/changes.patch). They are not a Git index/history diff.
New evidence is confined to `docs/evidence/corrections/`. Original measurements are retained;
their old manifest describes the original state, not the corrected source tree.

At this historical execution checkpoint, `.git` was empty/invalid, so Git index/history
checks were unavailable. The later repository initialization, index checks and first commit
are recorded in the engineering log; this report does not attribute them to the corrective run.

## Acceptance assessment

H-01 and M-01 through M-04 are fixed and verified at their stated levels. Phase 1 functional
acceptance passed on the measured runtime. Broader Python reproducibility remained partial
and Git validation was unavailable at that checkpoint. This run did not exercise a fresh
volume, real ambiguous-network COMMIT, another Python runtime, host power failure or any
later-phase experiment. Subsequent fresh-volume results are recorded separately in the
[reproducibility report](phase1-reproducibility-report.md).
