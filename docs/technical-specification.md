# DBResilience — Technical specification

DBResilience is an independent Transaction, WAL & Disaster Recovery Lab built around
PostgreSQL. PostgreSQL supplies ACID transactions, WAL and crash recovery. The project
supplies orchestration, guarded fault injection, invariant validation, test automation,
observations and reproducible evidence; it does not implement a custom WAL or storage engine.

This document preserves the technical requirements of the original requirements baseline
dated 2026-10-23, SHA-256
`11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615`.
Personal background and conversational execution instructions are omitted; repeated technical
requirements are consolidated. The original is retained locally, unchanged and untracked.
Requirements and examples below are targets, not claims that an experiment has run.

Phase 1 is implemented; authorized Phase 2 work is reported separately in the
[Phase 2 report](phase2-report.md). Phases 3–5 remain future specifications requiring
separate explicit authorization. Actual results and limitations are recorded in
[testing](testing.md), [the engineering log](engineering-log.md) and [limitations](limitations.md).

## 1. Purpose and boundaries

The lab must demonstrate transaction correctness, recovery, backups, replication and
operational measurement using exclusively synthetic financial data. It is independent of
MiniDB and Oracle Performance Analyzer: do not import their code, architecture, data or scripts.
Do not connect corporate/production databases, process real money, expose PostgreSQL publicly
or run failure experiments outside the isolated local lab.

The eventual end-to-end demonstration is:

1. Generate synthetic accounts with known initial balances and total.
2. Execute transfers with correct COMMIT and ROLLBACK behavior.
3. Interrupt a client during an open transaction and verify absence of partial commits.
4. Abruptly terminate only the lab PostgreSQL container, restart it and verify invariants,
   acknowledged commits and recovery logs.
5. Take a base backup, archive WAL, mark a recovery point, perform a destructive operation
   only on disposable synthetic data and restore an alternative isolated cluster using PITR.
6. Initialize a read-only standby, observe lag, isolate primary loss and demonstrate controlled
   manual promotion with fencing.
7. Report recovery times, lag, tests and limitations. A final static showcase may present
   real sanitized artifacts; it must not invent telemetry.

The repository must remain independent. Repository creation, publication, commits, pushes,
deployment and new external-service access require explicit authorization. The repository is licensed under MIT
(chosen by the owner on 2026-12-05). Public documentation, code, identifiers and commit messages use English;
engineering communication and review use Spanish.

## 2. Technology and environment requirements

| Layer | Default | Condition |
| --- | --- | --- |
| Database | PostgreSQL 18 | Verify official image availability and compatibility in Phase 1; pin a verifiable version. |
| Containers | Docker Engine and Docker Compose V2 | Local reproducible, isolated environment. |
| Automation | Python 3.12+, standard library, psycopg 3 | Transactions, CLI, scenarios and observations; simple CMake-free Python project. |
| Testing | pytest, optional pytest-cov, Ruff; mypy when useful | Deterministic tests and appropriate quality checks. |
| Backups | pgBackRest | Physical backup, WAL archiving and restore, starting in Phase 3. |
| Replication | PostgreSQL physical streaming replication | Standby and controlled promotion, starting in Phase 4. |
| Observations | JSON/CSV and SQL metrics | Prometheus/Grafana optional after correct basic measurements. |
| Static web | React, TypeScript, Vite | Phase 5 only. |
| Hosting | Cloudflare Pages and GitHub | Publication only after explicit authorization and review. |
| Host | Arch Linux | Document portable commands or identify the shell; the developer shell may be Fish. |

Inspect the working directory, repository state, OS/distribution, kernel, shell, Python,
virtual environment support, Docker Engine/Compose, Git and available PostgreSQL client
before changing the environment. Record exact versions, daemon access, port conflicts and
relevant existing resources. Do not modify other repositories or unrelated services/resources.

Explain missing dependencies and minimal Arch Linux installation steps before host changes.
Do not alter services or Docker group membership without discussing effects and obtaining
authorization. Docker access can effectively grant root-level host privileges. Illustrative
inventory commands, not execution evidence:

```bash
uname -a
cat /etc/os-release
docker --version
docker compose version
python --version
psql --version || true
git --version
```

Pin reproducible PostgreSQL images, pgBackRest, Python and dependencies. Record the actual
PostgreSQL version before closing Phase 1; a floating `postgres:18` tag alone may change.
Prefer a compatible patch tag or verified immutable digest; never invent versions/digests.
PostgreSQL 18's official image defaults to `/var/lib/postgresql/18/docker` and recommends
mounting the volume at `/var/lib/postgresql`. Verify the real image/Dockerfile rather than
copying older PostgreSQL 17 volume instructions.

## 3. Target architecture and trust boundaries

```mermaid
flowchart TB
    Dev[Developer / CLI / pytest] --> Controller[Python scenario controller]
    Controller --> Transactions[Transfer service + integrity checks]
    Controller --> Injector[Guarded failure-injection adapter - Phase 2]
    Transactions --> Primary[(PostgreSQL primary)]
    Injector -. only verified lab containers .-> Primary
    Primary --> Archive[pgBackRest / WAL archive - Phase 3]
    Archive --> Recovery[(Isolated PITR restore instance)]
    Primary --> Standby[(Read-only streaming standby - Phase 4)]
    Controller --> Reporter[Sanitized JSON / CSV / Markdown]
    Recovery --> Reporter
    Standby --> Reporter
    Reporter --> Site[Static showcase - Phase 5]
```

- Use a distinctive Compose project such as `dbresilience_lab`, with a separate identity
  for destructive experiments and restore targets. Containers and volumes must belong to it.
- Do not publish services to the Internet. Publish PostgreSQL only if needed, bind to
  `127.0.0.1` and allow a configurable host port to avoid conflicts.
- Load passwords, replication credentials and keys from ignored local configuration or
  platform secrets, never source, CSVs, logs or captures.
- Do not mount `/var/run/docker.sock` in a general-purpose application container or grant
  elevated privileges without review. If Docker control is needed, run it on the host
  through a strictly limited interface.
- Before a fault/lifecycle operation, verify Compose project, container labels, expected
  identifier, environment and operation type. Reject mismatches safely.
- Prohibit global cleanup by default, including `docker system prune`, `docker volume prune`,
  volume-removing Compose commands without a verified project, and ambiguous `rm -rf` paths.
  Never automatically delete valuable data/backup volumes. Destructive tests need disposable,
  labeled instances created specifically for the scenario.

Keep infrastructure, transaction logic, integrity checks and reporting responsibilities
separate. The following layout is suggested, not a requirement to create empty future files:

```text
DBResilience/
  README.md
  .gitignore
  .env.example
  pyproject.toml
  compose.yaml
  infra/
    postgres/
    pgbackrest/                 # Phase 3
    replication/               # Phase 4
  src/dbresilience/
    __init__.py
    cli.py
    config.py
    database.py
    transfers.py
    integrity.py
    scenarios.py
    fault_injection.py         # Phase 2
    wal_inspector.py           # Phase 2
    backup.py                  # Phase 3
    recovery.py                # Phase 3
    replication.py             # Phase 4
    reporting.py
  sql/
    001_schema.sql
    002_seed.sql
  tests/
    unit/
    integration/
    crash/                     # Phase 2
    recovery/                  # Phase 3
    replication/               # Phase 4
  scripts/
    run_phase1_demo.sh
  docs/
    technical-specification.md
    architecture.md
    transaction-model.md
    recovery-model.md          # Phases 2–3
    security-and-safety.md
    testing.md
    experiments.md
    engineering-log.md
    limitations.md
  reports/                     # Sanitized artifacts, when authorized
  portfolio/                   # Phase 5 only
```

A simpler structure is acceptable if the reason and responsibility boundaries are documented.
Do not create empty future-phase implementations to imply progress.

## 4. Data model and transaction requirements

Money must use integer minor units or exact NUMERIC; never FLOAT/DOUBLE PRECISION or binary
rounding comparisons. The minimum logical schema is:

- `accounts`: account ID, synthetic owner label, nonnegative `balance_cents BIGINT`, creation
  and update timestamps.
- `transfers`: UUID idempotency key, source/destination accounts, positive amount, final state
  and confirmation timestamp.
- Recommended `ledger_entries`: matching debit and credit per confirmed transfer, with
  keys/constraints preventing duplicates and a documented relationship to materialized balances.
- `scenario_runs` / `scenario_events`, or external JSON equivalents: experiment identifiers
  and phases, without credentials.

Required invariants:

1. Account balances are nonnegative when overdrafts are prohibited.
2. A successful transfer of X subtracts X from source and adds X to destination; total balance
   is conserved in the absence of deposits/withdrawals.
3. Cancelled/aborted transfers do not change visible committed state.
4. Retrying the same idempotency key never debits twice; return the stored result or a
   coherent response.
5. Confirmed transfer records and their complete balance/history changes agree in both directions.
6. If a double-entry ledger is used, debit/credit sum to zero per confirmed transfer.
7. Restarted state is consistent with acknowledged commits and verified configuration guarantees.
8. In Phase 4, account for standby lag; asynchronous replication must not be evaluated as synchronous.

Each `transfer(from, to, amount, transfer_id)` must use **one database transaction on one
connection**. Validate IDs, positive amount, distinct accounts, sufficient funds and overflow.
Lock both accounts in deterministic order and document `SELECT ... FOR UPDATE` and the selected
isolation level. Write balances, transfer and accounting history before COMMIT in that same
transaction. Do not assume atomicity across multiple connections.

Report success only after server confirmation of COMMIT. A connection lost during COMMIT
may leave the result unknown; distinguish uncertainty from demonstrated rollback and reconcile
using the original idempotency key/status query rather than blindly repeating a debit.
Test concurrency and cancellation without using arbitrary sleeps to establish ordering.

## 5. Phased delivery and acceptance

Work proceeds one phase at a time with explicit authorization for the next. At each boundary
record implemented/deferred scope, changed files and decisions, exact environment/versions,
executed commands, full test output and passed/failed/skipped counts, functional examples,
invariant evidence, safety controls, limitations/untested cases, updated documentation and
Git status with a proposed commit message. Explain acceptance against evidence. Commits,
pushes and later-phase actions are separate authorized operations, never automatic.

### Phase 1 — Infrastructure & Transaction System

**Goal:** reproducible PostgreSQL infrastructure with correct, verifiable synthetic transactions.

Deliver:

- Python package, `pyproject.toml`, virtual environment and safe configuration; Python 3.12+
  and psycopg 3 with robust connection management, without an unnecessary web framework/server.
- One PostgreSQL 18 primary in a distinctive Compose project, persistent named volume with
  the correct version-specific mount, healthcheck and optional loopback-only configurable port.
- `.env.example`, ignored real secrets, versioned initialization SQL, privileged bootstrap
  administration separated from a minimum-privilege application role; no unsafe scripts/socket mount.
- Deterministic synthetic seed, atomic transfer, balance query and automated integrity CLI;
  optional account creation and transfer listing. Exact cent balances and schema constraints;
  transfer audit records and preferably a balanced double-entry ledger.
- Explicit COMMIT, ROLLBACK, exception, idempotent retry and ambiguous-COMMIT behavior;
  ordered account locking and input validation.
- Fast unit tests, isolated integration tests and documented startup/shutdown workflow.
- README quickstart and `docs/architecture.md`, `docs/transaction-model.md`,
  `docs/security-and-safety.md`, `docs/testing.md`, `docs/engineering-log.md`, `docs/limitations.md`.

Minimum verification:

1. Normal startup connectivity and healthcheck.
2. Valid transfer conserves total, stores one UUID and has correct ledger/balances.
3. Insufficient funds, invalid amounts and nonexistent accounts leave committed balances unchanged.
4. Exception before COMMIT rolls back.
5. Same-UUID retry never duplicates a debit.
6. Concurrent transfers with stable lock order preserve invariants without negative balances/double spend.
7. Normal container shutdown/restart preserves data and the persistent volume.
8. Data/logs exclude passwords; the real environment file is ignored.
9. Integration uses only the verified isolated lab database/schema, never other user clusters.

**Acceptance:** actually executed green unit/integration suites, repeatable Arch Linux demos,
automated invariants, secure naming/volumes/credentials/loopback, exact commands and current
documentation/limitations. Verify restricted-role connectivity, no unrelated resource access
or later-phase features, and accurately separate PostgreSQL ACID guarantees from application
protocol. No custom WAL or destructive/crash experiments in this phase; no PITR, pgBackRest,
replication, Prometheus/Grafana, website or deployment. Do not progress automatically.

### Phase 2 — WAL Inspection & Crash Consistency

**Goal:** investigate real PostgreSQL WAL guarantees and verify process/container crash consistency.

Deliver:

- Safe inspection of LSN, WAL statistics, `fsync`, `synchronous_commit`, `full_page_writes`,
  `wal_level` and checkpoints using supported SQL/PostgreSQL tools.
- Per-scenario IDs, configuration, acknowledged commits, last observed transaction, relevant
  LSN, timestamps and integrity results.
- Fault injection restricted to label-verified lab containers, never host processes or others.
- Distinct scenarios for normal client termination, abrupt client termination, lab primary
  SIGKILL and real power loss. SIGKILL is not evidence of power failure or lost kernel cache.
- Restart → healthcheck → integrity → recovery-log inspection cycles.

Test termination with an open transaction, acknowledged commit before crash, crash under
sustained load, exception rollback, ledger integrity and repeated fixed-seed runs. Capture
uncertain COMMIT outcomes and reconcile idempotently. Do not disable `fsync` to claim durability.

**Acceptance:** verified invariants after each reproducible recovery, declared repeated
scenarios, real output and explicit limits. PITR remains outside this phase.

### Phase 3 — Physical Backups & Point-in-Time Recovery

**Goal:** real physical backup and PITR without damaging the primary or the only valid backup.

Deliver:

- PostgreSQL-compatible pgBackRest service/configuration, WAL archive, permissions and a
  backup repository separate from primary storage.
- `stanza-create`, `check`, backup, backup validation and restore procedures with actual
  tool versions/results.
- A valid backup before the desired recovery point; reproducible restore point/timestamp,
  later transactions and intentional accidental-deletion simulation only on disposable synthetic data.
- Restore to a second isolated cluster, retaining the original for comparison. Verify
  included/excluded transactions and all invariants in the restored cluster.
- Observed RPO: last recovered confirmation and work excluded by the target. Observed RTO:
  defined interval from recovery decision to verified-ready database. Earlier PITR can
  deliberately exclude later transactions.
- Visible archive failure when WAL cannot be stored; `archive_command` must never fake success.

Test complete backup/validation, successful PITR, missing required WAL or safely simulated
backup corruption, retention, permissions, unchanged target before restore and subsequent
comparison. Never delete all project volumes to demonstrate recovery.

**Acceptance:** repeatable isolated backup/PITR, explained timeline/target, verifiable evidence
and scripts guarded against path mistakes.

### Phase 4 — Streaming Replication & Controlled Failover

**Goal:** physical replication and safe promotion in a two-node lab; manual failover is not
enterprise automatic high availability.

Deliver:

- Separate primary/standby containers, restricted replication role, authentication and
  replication connections limited to the internal Compose network.
- Consistent standby initialization, `standby.signal`, replication connection and own storage.
- Verified standby `pg_is_in_recovery() = true` and read-only behavior; capture
  `pg_stat_replication`, `pg_stat_wal_receiver`, received/replayed LSN and byte lag where possible.
- Isolated primary-loss scenario, verifiable replay wait and mandatory fencing: old primary
  stopped and unable to accept writes before explicit supported promotion.
- Verified writes on the new primary and no two active writers.
- Document timeline divergence and old-primary reintegration as a separate reprovisioning/
  `pg_rewind` procedure under verified conditions; never reactivate it automatically.
- Measured RTO from the defined failure to the first successful verified write; RPO from
  old-primary acknowledged transfers unavailable on the new primary, with transparent
  methodology and possible asynchronous-replication loss.

Test connection/reconnection, initial synchronization, read-only standby, safe deliberate
lag, primary termination, promotion only after fencing, unsafe-promotion refusal and invariants.

**Acceptance:** reproducible manual failover, anti-split-brain controls, actually measured
lag/RPO/RTO and explicit limitations.

### Phase 5 — Engineering Quality, Observability & Recruiter Showcase

**Goal:** make the preceding four labs verifiable and reproducible by an independent engineer.

Deliver:

- Non-destructive GitHub Actions scenarios on isolated runners with time/resource limits.
  Costly/destructive tests belong in a separate pipeline only when a dedicated runner can
  isolate volumes and provide adequate safeguards.
- Reasonable coverage, Ruff, useful typing/linters, configuration-security tests, lab data
  and reproducible demos.
- Real JSON/CSV metrics with documented schema, samples, medians, dispersion, environment
  limits, timestamps and PostgreSQL version; readable reports and recovery charts.
- Optional Prometheus/Grafana only after correct basic metrics, without delaying closure
  for unnecessary observability infrastructure.
- Professional README, diagrams, execution instructions, WAL/PITR/replication/testing/
  performance documentation, decisions and limitations.
- Static React/TypeScript/Vite `portfolio/`, no backend or real database connection:
  interactive architecture and recovery scenario, imported sanitized labeled results and
  links to repository/evidence. A visualization must not imply that it runs PostgreSQL.
- Cloudflare Pages connected to GitHub only after explicit authorization, using `portfolio/`
  as build root for Vite where appropriate. Review secrets, builds, links, device layouts,
  accessibility and headers. Do not add a persistent backend that executes actual faults.
- Final architecture/decision review and technical interview preparation after all five
  phases and final review are complete.

**Acceptance:** clean repository, reproducible tests, security policy, honest visualization,
real metrics, consolidated documentation and a functioning public demo only when deployment
is authorized.

## 6. Required verification scenario catalog

| ID | Scenario | Required observation / limit |
| --- | --- | --- |
| TX-01 | Valid transfer | Conserved total and correct ledger. |
| TX-02 | Insufficient funds | No committed balance changes or partial effects. |
| TX-03 | Error before COMMIT | Previous state visible after rollback. |
| TX-04 | Same-ID retry | No double debit. |
| TX-05 | Concurrent transfers | No negative balances/double spend under documented isolation. |
| CR-01 | Terminate client with open transaction | No partial committed changes. |
| CR-02 | Lab PostgreSQL SIGKILL | Consistency after restart and acknowledged-commit evidence. |
| CR-03 | Interruption during COMMIT | Uncertain outcome and reconciliation; no invented lost-ACK certainty. |
| WAL-01 | LSN/checkpoint inspection | Before/after configuration and LSN. |
| BK-01 | Complete backup and restore | Valid, readable second cluster. |
| PITR-01 | Synthetic deletion after restore point | Earlier state restored; later losses documented. |
| PITR-02 | Required WAL absent | Controlled diagnostic restore failure, no false success. |
| REPL-01 | Streaming standby | Observed LSN, state and lag. |
| REPL-02 | Promotion with fencing | One writer and repeatable measurements. |
| REPL-03 | Unsafe promotion attempt | Operation rejected. |

Keep IDs/semantics stable and record them in `docs/experiments.md` or equivalent. Add scenarios
progressively in their authorized phases; the catalog is not evidence of implemented features.

## 7. Evidence, measurements and benchmarking

Every published number in README, reports or the site must come from an actual run with a
consultable source artifact. Never invent timings, results, percentages or screenshots.
Per scenario retain at least:

- Scenario ID, software version, commit hash when available, seed and configuration.
- UTC date, environment, images/packages and PostgreSQL version.
- Event sequence, durations and explicitly defined start/end points.
- `passed`, `failed`, `skipped` or `inconclusive`, with a reason where applicable.
- Checked invariants and verification queries.
- Relevant WAL configuration and failure method.
- Backup, restore point, timeline and target for recovery scenarios.
- LSN/lag, both node states, synchronous/asynchronous mode, promotion/fencing for replication.
- Sanitized test output, relevant logs, reports and diagrams without credentials.

Definitions:

- **Target RPO:** acceptable data loss defined as a requirement, never assume zero.
- **Observed RPO:** transactions/time of commits excluded from recovery, with uncertainty
  bounds if exact measurement is unavailable.
- **Target RTO:** acceptable outage defined as a requirement.
- **Observed RTO:** defined measured time until verifiably restored service; separate
  detection, action, startup and validation when possible.
- **Acknowledged commit:** client confirmation received before interruption. Identify
  uncertain commits separately.
- **PITR:** deliberate restoration to a historical state does not imply lossless recovery.
- **Warm/cold cache:** do not claim cold-storage tests without supporting controls.

Example schema only, not experimental output:

```json
{
  "schema_version": 1,
  "scenario_id": "CR-02",
  "run_id": "<generated-on-execution>",
  "started_at_utc": "<record-at-runtime>",
  "postgres_version": "<capture-from-server>",
  "status": "<passed|failed|skipped|inconclusive>",
  "failure_method": "postgres-container-sigkill",
  "integrity_checks": {},
  "recovery_duration_ms": null,
  "notes": [],
  "artifacts": []
}
```

Never interpret `null` as zero. Show unavailable metrics as **Not measured**, not an improvement.

## 8. Security, privacy and operational safety

These controls take priority over convenience and automation:

1. Run experiments only in lab containers with synthetic data, never personal files or
   production servers.
2. Fault injection fails closed on unexpected labels/names/resources; include negative tests.
3. Dry-run and review targets before destructive actions. PITR/promotion need isolated
   environments created for those scenarios.
4. Separate primary, standby, pgBackRest repository and restore-target storage. Never restore
   into an unknown/nonempty directory without strict validation.
5. Never delete the last known backup or use global Docker cleanup/unsafe database-path wildcards.
6. Exclude real `.env`, `.pgpass`, passwords, secret DSNs, private certificates, Docker data,
   sensitive dumps and credential-bearing logs. Use ignore rules, secret scanning and useful
   placeholder templates.
7. Publish PostgreSQL on loopback only when essential. Use SCRAM-SHA-256 or another supported
   minimum-privilege lab policy; never `trust` on an interface reachable from foreign networks.
8. Review Docker privileges and the host environment before privilege instructions; Docker
   access can be equivalent to host root.
9. No secrets/private endpoints in JS, Vite, Actions logs or Cloudflare Pages. The site is
   static and uses sanitized measurements.
10. Do not promise automatic HA, power-loss recovery, zero data loss, physical-corruption
    tolerance or continuous availability without matching architecture and evidence.
11. Preserve historical statistics immutably; add versioned new measurements rather than
    silently replacing previous observations.
12. Review Git metadata privacy, license, dependencies and responsible disclosure procedures
    before final closure.

## 9. Engineering quality and review requirements

- Keep changes small, verifiable and within one phase. No automatic commits/pushes or silent
  main-branch changes; review the diff and require explicit authorization.
- Log meaningful attempts, failures, corrections and outstanding work in the engineering log.
- Distinguish reported execution from independent user/CI verification. A missing Docker/
  resource dependency means **not run** or **skipped**, never passed.
- Separate costly/restart integration tests from unit tests and require verified lab identity.
- Use a simple reference model for invariants; assert exact values/final states, not only exit codes.
- Review connection errors and COMMIT completion; uncertain outcomes are not confirmed rollbacks.
- Verify site charts against source reports and label simulated visualization honestly.
- Use reviewed pull requests and passing GitHub Actions before merge; never silently modify
  a user's main branches.

Final documentation must let an independent engineer quickly understand the problem, lab
solution, services/storage/trust boundaries, exact transaction/failure/backup/PITR/standby
demonstrations, tests/invariants, measured RPO/RTO/lag/latency and environment. Explain WAL,
checkpoints, retention, idempotency, locking, asynchronous replication, fencing and crash
consistency decisions and their risks. Explicitly distinguish a local lab from a banking
service, exposed production PostgreSQL, enterprise automatic HA or zero-loss guarantee.

Document advanced observability, configured synchronous replication, remote backups,
retention monitoring and safe failover orchestration as future work until implemented.
The final static showcase should be accessible, usable, include architecture/recovery visuals
and connect measured figures to code and evidence.

## 10. Reference documentation and technical review coverage

Verify applicable official versions when implementing; these references do not prove that a
particular local configuration was tested:

- [PostgreSQL 18 WAL configuration](https://www.postgresql.org/docs/18/runtime-config-wal.html)
- [Continuous archiving and PITR](https://www.postgresql.org/docs/18/continuous-archiving.html)
- [Streaming replication and standby](https://www.postgresql.org/docs/18/warm-standby.html)
- [Replication configuration](https://www.postgresql.org/docs/18/runtime-config-replication.html)
- [Recovery configuration](https://www.postgresql.org/docs/18/recovery-config.html)
- [pgBackRest user guide](https://pgbackrest.org/user-guide.html)
- [pgBackRest command reference](https://pgbackrest.org/command.html)
- [Compose quickstart and healthchecks](https://docs.docker.com/compose/gettingstarted/)
- [Compose services](https://docs.docker.com/reference/compose-file/services/)
- [Official PostgreSQL image and PGDATA layout](https://hub.docker.com/_/postgres)
- [psycopg 3](https://www.psycopg.org/psycopg3/docs/)

Technical review must cover atomicity/consistency/isolation/durability versus idempotency and
exactly-once claims; LSN/WAL/fsync/synchronous_commit/checkpoints/dirty pages; COMMIT and lost
acknowledgements; crash recovery versus backup/restore/PITR/replication; asynchronous data
loss; split-brain/fencing/promotion checks; target versus observed RPO/RTO; verified restores
rather than backup creation alone; and local reproducibility versus enterprise operation.
