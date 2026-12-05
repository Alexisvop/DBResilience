# Phase 1 final reproducibility report

> Historical PostgreSQL reproducibility record. Results describe this execution period.
> Public derivatives are documented in [evidence provenance](evidence/sanitized/README.md);
> subsequent source-control changes are recorded in the [engineering log](engineering-log.md).

Executed 2026-10-24 UTC / America/Mexico_City. Scope: clean, independent PostgreSQL
bootstrap and normal persistence only. No later-phase experiments were included.

## Outcome

**PASS for fresh PostgreSQL reproducibility on the measured Python 3.14 runtime.** A missing
named volume initialized a different PostgreSQL cluster. Synthetic initialization, transfer,
idempotency, rejection, integrity and normal stop/start all passed. The original lab retained
the same container/start time/restart count, both database snapshots, cluster and volume.
Both installations remain available; no resource was deleted or automatically cleaned up.

## Identity and environment

| Item | Independent installation | Protected original |
| --- | --- | --- |
| Compose project | dbresilience_fresh_phase1_20261024 | dbresilience_lab |
| Host endpoint | 127.0.0.1:55433 | 127.0.0.1:55432 |
| Volume | dbresilience_fresh_phase1_20261024_pgdata | dbresilience_lab_pgdata |
| Network | dbresilience_fresh_phase1_20261024_lab | dbresilience_lab_lab |
| Cluster identifier | 7700126836146188331 | 7700042295218901035 |
| Private configuration | .local/fresh-phase1/.env | .env |
| Passwords and marker | New independent values; mode 0600 | Preserved; mode 0600 |

New container ID: `d28803f46f60322bdc82c0f1ec6c3d8de54b2b1e528460390787f05d745cae1c`.
Original ID: `dd402dfe6fce5d8e43662d8a93dededf6ba5d9ac5bc7587a7ddf3bceede56b87`.
Original start time stayed `2026-10-24T02:43:05.729798625Z`, restart count stayed zero.

PostgreSQL 18.6 (Debian 18.6-1.pgdg12+2), image:
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
Mount `/var/lib/postgresql`; PGDATA `/var/lib/postgresql/18/docker`.
Arch Linux, kernel 7.2.11-arch1-1 x86_64, Python 3.14.8, psycopg 3.3.6, pytest 9.1.1,
Ruff 0.17.2, Docker 29.9.2, Compose 5.6.1, Git 2.56.0. No dependency upgrades/installations.

## Minimal identity changes and fail-closed controls

- Config retains the original default and accepts a separately selected private DBR_ENV_FILE.
  DBR_PROJECT must match `dbresilience_[a-z0-9_]{1,35}`; the expected volume is derived.
- Compose commands explicitly select the same project/file. Container project/service/scope,
  immutable image, endpoint, mount and actual volume labels are checked before lifecycle/test
  operations. Bootstrap SQL records the configured project; every connection checks it along
  with phase, private token and actual database. Existing original metadata needs no migration.
- Role and database names remain fixed inside separate clusters. Passwords and marker differ.
  The preflight checks they do not overlap with the protected installation's secrets.
- Before creation, no container/project, expected volume or network existed, the port could be
  bound, and rendered Compose selected the pinned image and exact expected mounts/endpoint.
  No arbitrary existing volume was accepted. Startup used --no-recreate and --no-deps.
- A second bootstrap attempt was rejected because resources already existed. Fresh credentials
  failed authentication at the original endpoint for both app/admin roles. A wrong project
  marker was rejected at the new endpoint. These checks performed no database writes.

The legacy COMPOSE constant and read-only environment script still identify the original lab;
all configurable integration/restart paths now use compose_command(config). No safety check
was disabled and no transfer algorithm, lock order or isolation level was changed.

## Actual functional and persistence results

| Check | Observed result |
| --- | --- |
| New volume / initialization | Resource absence recorded; initdb and initialization SQL completed |
| Empty database | Zero accounts/transfers/ledger rows before seeding |
| Roles | Admin authenticated; app restricted; object owner NOLOGIN |
| TCP readiness | 127.0.0.1:5432 accepting; container healthy |
| Seed | 10 inserted, then 0 on repeated seed |
| Transfer | UUID 44444444-4444-4444-8444-444444444444; 12345 cents; confirmed |
| Exact balances | Account 1: 87655; account 2: 112345; other eight: 100000 each |
| Replay | Same UUID/payload; replayed=true; complete snapshot unchanged |
| Insufficient funds | Exit 2, rejected; complete snapshot unchanged |
| Ledger | One transfer, exactly (account 1, -12345) and (account 2, +12345) |
| Integrity | Total and initial total 1000000; negative/unreconciled/unbalanced counts zero |
| Normal stop/start | Same container/volume; complete account/transfer/ledger snapshots identical |
| Integration isolation | All 42 cases ran against the new dbresilience_test; application snapshot unchanged |
| Original lab | Both DB snapshots, cluster, container/start time/restart count/mounts/ports unchanged |

New application snapshot before/after normal restart and after integration:
`7d0c1d881deba311956cc41f6d6490af66c198cae0c22b4e7218af647859c18e`.
Original application snapshot:
`81d729ddec247caf0ccb7437a2b73c7738042eee5ebdcb3b8d7ffdf5a2a1007e`.
Original test snapshot:
`b7d3cbb7bad12c60ebc814a6a00356628dc4ed3d9c4f7e7de2f256d47fe8accf`.
The new test database's own integration restart snapshot was
`0ae10da90c7f67233c0405fd19e434cf11344806d30c2457aecc94225072b1d4`.

TX-03 additionally verified rollback after actual balance/transfer writes and before COMMIT
against the new test DB. The standalone insufficient-funds example is a rejected request,
not evidence of COMMIT uncertainty or a server crash. No crash injection was performed.

## Tests, commands and evidence

Configuration/connection/restart targeting changed, so rerunning the affected suites was
necessary: **88 unit tests passed in 0.65s**, **42 integration tests passed in 19.30s**,
zero failed/skipped. New 25 unit cases check identity selection and rejection of unexpected
names, markers, container project/service/scope/endpoint/image/mount/socket and volume labels.
The full suites include these cases; counts are not added twice.

Ruff check and format check passed (21 files formatted). An intermediate unused sys import
failed lint; corrected result and original failure are retained. Initial sandbox Docker denial
failed closed; approved execution then succeeded. Resource-reuse refusal intentionally exits
1 and is separate from passing tests. Secret scans include both private files without printing
values. A filesystem diff and exact execution commands are retained alongside full outputs.

- [Top-level commands](evidence/sanitized/fresh-phase1-20261024/commands.jsonl)
- [Bootstrap commands](evidence/sanitized/fresh-phase1-20261024/bootstrap/commands.jsonl)
- [Readable commands and verification probes](evidence/sanitized/fresh-phase1-20261024/verification-commands.md)
- [Initialization and restart server log](evidence/fresh-phase1-20261024/bootstrap/server-log.txt)
- [Bootstrap result](evidence/fresh-phase1-20261024/bootstrap/result.json)
- [Unit output](evidence/sanitized/fresh-phase1-20261024/unit-final.txt)
- [Integration output](evidence/sanitized/fresh-phase1-20261024/integration-new-lab.txt)
- [Final runtime and original comparison](evidence/sanitized/fresh-phase1-20261024/final-runtime.json)
- [Expected reuse refusal](evidence/sanitized/fresh-phase1-20261024/reuse-refusal.txt)
- [Changed files](evidence/fresh-phase1-20261024/changes.txt)

## Procedure and verification boundaries

The complete reproducible procedure is [fresh-install.md](fresh-install.md). The validator
retains resources and refuses reuse; select a new identity/port/path for another clean run.
Two normal stop/starts occurred on the new lab: standalone persistence and the full suite's
restart test. The original lab was never stopped, restarted, recreated or reset.

Declared package floor: Python >=3.12. Actually executed: CPython 3.14.8/Linux x86_64.
Unverified: 3.12/3.13 runtime execution, compatible binary hash locks and the <3.13 conditional
typing-extensions dependency. A clean Python environment was not installed during this task;
the demonstrated clean installation is PostgreSQL, using the verified existing environment.

Git metadata was empty/invalid at this historical execution checkpoint. No Git mutation
or deployment occurred during the bootstrap run. The original requirements baseline
remained unchanged; later source-control closure is recorded separately in the engineering log.

Phase 1 clean PostgreSQL reproducibility is demonstrated. Broader Python verification and
a clean-host Python installation remain unverified; PostgreSQL-only bootstrap does not
establish those capabilities.
