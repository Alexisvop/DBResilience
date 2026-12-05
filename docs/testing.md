# Verification

## Latest qualification (2026-12-05, Milestone 4: CI, results and documentation)

Unit suite: **654 passed**, zero failed or skipped; Ruff lint and format pass.
`test_results.py` adds 14 cases. They check that:

- the committed `results/` match a fresh build, and every artifact hash matches its file;
- failed attempts are kept, and raw run statuses are never rewritten (CR-LOAD: runs
  `passed`, verdict NOT VERIFIED);
- unmeasured values stay `null`;
- verdicts agree with `docs/experiments.md`;
- the schema validator rejects malformed records.

That agreement check caught REPL-02 still marked PASS in the catalog document. It is now
PASS WITH LIMITATIONS, because the specification asks for repeatable measurements.

CI (`.github/workflows/ci.yml`) now also runs `scripts/build_results.py --check`, and a
separate job runs gitleaks 8.30.1. That job downloads a pinned release whose SHA-256 is
verified, then scans the Git history and the checked-out tree. Before pushing, gitleaks
was simulated locally on an exact copy of the files to be committed: no findings. The
working-tree fingerprint for the `testing.md` false positive was removed after the
sentence that triggered it was reworded.

## Qualification (2026-12-05, Milestone 3: replication controller)

Unit suite: **640 passed**, zero failed or skipped; Ruff lint and format pass.
`test_replication.py` adds 30 cases:

- container and volume identity, including a fenced (disconnected, exited) old primary;
- every promotion-guard reason, plus a refused promotion that never opens a connection;
- `up` and a second `repl02` refused after failover;
- dry-run and confirmation;
- load outcome classification (ACK, commit unknown, connection failure);
- the scenario evaluators, including a regression for the `inet` mask bug;
- static checks of the Compose file, `pg_hba`, roles and the standby entrypoint.

The real scenarios ran through the controller ([evidence](evidence/replication/README.md)).

## Qualification (2026-12-05, Milestone 2: PITR controller)

Unit suite: **610 passed**, zero failed or skipped; Ruff lint and format pass. Fewer tests
than after Milestone 1 (697), because the backup validators were refactored to the new lab:
the repository-path, credential and gated-probe cases of the retired design were removed.
New cases cover the controller (`test_pitr.py`), including: dry-run/confirmation refusal,
removal limited to disposable volumes, evaluators that fail closed, and raw inspect output
never being logged. A regression test covers the `immediate`-target options.

`tests/integration/test_pitr.py` is read-only and opt-in (`DBR_PITR=1`). With the primary
stopped it gave 1 passed, 1 skipped. The real experiments ran through the controller and are
recorded in the [PITR evidence](evidence/pitr/README.md).

## Unit qualification (2026-12-05, after controller retirement)

The gated Phase 3B controller and its tests were removed (see the
[Phase 3 archive](archive/phase3/README.md)). The safe unit suite ran **689 passed** after the removal,
zero failed or skipped. Milestone 1 then added PITR infrastructure consistency tests
(`test_pitr_infrastructure.py`) and an order-independent mount check: **697 passed**. Ruff lint and format checks pass. The kept Phase 3 tests
(`test_phase3_safety.py`, `test_phase3_backup.py`, `test_phase3_recovery.py`,
`test_phase3_remediation.py`) cover the backup/restore validators that the new controller
will reuse. The previous 1344-pass count included 655 tests of the removed controller.
No integration, restart or Phase 3 runtime suite was executed.

Real continuous archiving, BK-01 backup/restore and PITR-01/PITR-02 remain NOT VERIFIED; no
recovery RPO/RTO has been measured. Historical counts below are separate runs, not
accumulated passes, and some describe tests that no longer exist in the tree.

Secret scanning: `gitleaks git . --log-opts=--all --redact` reports no leaks after the reviewed
false positives in `.gitleaksignore`; see [security](security-and-safety.md#secret-scanning).

## Historical post-recovery bootstrap transition

The [transition preparation](archive/phase3/phase3b-post-recovery-bootstrap.md) adds 51 synthetic security
regressions. New complete safe execution: 1319 passed, zero failed/skipped, in 6.21s;
focused transition/bootstrap/retirement/reconciliation: 293 passed in 3.15s. Runtime source,
mount and authorization guards remain enabled; new permit/reservation files are absent.
No PostgreSQL initialization, SQL or service container operation was executed in preparation.
See the [evidence index](evidence/phase3b-post-recovery/README.md) for exact results and limits.

## Historical Recovery B reboot correction qualification

The [reboot correction](archive/phase3/phase3b-recovery-b-reboot.md) adds 36 deterministic regressions.
Fresh complete safe run: 1268 passed, zero failed/skipped, in 5.85s; focused recovery and
reconciliation run: 110 passed in 0.65s. Real Docker use is limited to read-only discovery
and a dry-run. Native retirement and PostgreSQL bootstrap remain NOT RUN. See the
[evidence index](evidence/phase3b-recovery-b-reboot/README.md) for exact commands and outcomes.

The [Recovery B preparation](archive/phase3/phase3b-recovery-b.md) passed **1232 safe tests in 5.19s**, zero
failed/skipped, adding 58 cases to the 1174 baseline. Focused B tests passed 58 in 0.38s.
They cover exact deletion allowlists, native identity/state, original controls, HMAC, new
grant expiry, replay/persistent intent, concurrency/source drift, unknown transport completion
and resolution semantics. Every DELETE is fake and live Docker sockets are denied by the
unit fixture. Real default CLI dry-runs passed without execution. Ruff/format pass (74 files).
See [the B evidence](evidence/phase3b-recovery-b/README.md); bootstrap remains independently blocked.

The [mount remediation](archive/phase3/phase3b-mount-remediation.md) passed **1174 safe tests in 5.05s**,
zero failed/skipped, including 46 new cases and the updated native omission acceptance case.
The focused bootstrap module passed 132 in 1.66s. Three fake-controller cases verify refusal
before start for unsafe access metadata; existing identity/HMAC/credential guards still pass.
Actual read-only observations reproduce the old failure and pass the corrected guard while
the container, zero-byte volumes, HOLD and expired permit remain unchanged. No runtime retry
ran. See [the remediation evidence](evidence/phase3b-mount-remediation/README.md).

The [controlled Gate 3 attempt](archive/phase3/phase3b-gate3-report.md) ran **1127 safe tests in 4.70s**
before creation and **1128 in 4.88s** after refusal, zero failed/skipped in both. Sixteen
new cases test native metrics, owned shutdown/no escalation/replay and Docker log frames;
one more reproduces Docker's omitted false mount field and the resulting HOLD. This last
case verifies current refusal, not an interoperability correction. Ruff/format pass (71 files).
The real controller created one container but never started it; no SQL/integration recovery
result is claimed. See [the execution evidence](evidence/phase3b-gate3/README.md).

The [Gate 3 preparation](archive/phase3/phase3b-gate3-preparation.md) passed a new complete run of
**1111 unit tests in 2.96s**, zero failures/skips, adding 88 cases to the 1023-case baseline.
Sixteen cover narrow reboot reconciliation, 69 cover bootstrap authorization, native/SQL
identity, mounts/credentials and storage holds, and three cover static startup safeguards.
Ruff lint/format pass (71 files). A separate actual read-only default bootstrap plan and
native preservation comparison passed. No container, initdb, SQL or pgBackRest operation ran.
See the [evidence index](evidence/phase3b-gate3-preparation/README.md); mocks do not prove startup.

The [Gate 2 execution](archive/phase3/phase3b-gate2-report.md) passed separate complete safe runs of
**1023 tests in 3.23s before provisioning and 3.32s afterward**, zero failed/skipped in each.
Four real new volumes/one bridge and private credentials were independently audited without
creating a container or connecting to PostgreSQL. Fourteen new cases cover explicit IPAM,
overlap/missing observations and the bounded exact host-route command allowlist. Actual
provisioning evidence is separate from mocks in the [Gate 2 index](evidence/phase3b-gate2/README.md).

The [Gate 2 preparation](archive/phase3/phase3b-provisioning.md) adds 86 safe cases. The new complete run
passed **1009 tests in 2.66s**, zero failed/skipped. Provisioning uses mocked native responses;
temporary files contain synthetic secrets only. A separate real read-only discovery/dry-run
passed; no resource creation, credential provisioning or database operation ran. Full output,
static checks and historical-attempt attribution are in the
[evidence index](evidence/phase3b-provisioning/README.md). The original execution locks remain.

The [runtime preparation](archive/phase3/phase3b-runtime-preparation.md) adds 234 safe cases. Its new full
execution passed **923 tests in 2.85s**, zero failed/skipped, using fake processes, synthetic
Docker/SQL observations and temporary files. Python format passes for 62 files; broad Markdown
formatting reports three preserved historical captures. See [current evidence](evidence/phase3b-preparation/README.md).
These observations do not qualify actual PostgreSQL, pgBackRest or PITR execution. The older
counts below retain their historical source attribution.

The [Phase 3A remediation](archive/phase3/phase3a-remediation.md) adds 96 focused regressions. The corrected
complete suite executed 689 safe cases, all passed in 2.36s, with zero skips/failures. The
593-case and 180-case records below retain their original implementation scope. See the
[new evidence](evidence/phase3a-remediation/README.md); no live recovery is verified.

Phase 3A adds 180 safe backup/recovery/safety cases to the existing 413-case suite.
See the [stage report](archive/phase3/phase3a-report.md) and [full check evidence](evidence/phase3a/README.md).
They use synthetic fixtures only; real BK-01/PITR-01/PITR-02 remain NOT VERIFIED.

## Phase 1 verification history and commands

Run from the project root with the pinned virtual environment:

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/ruff format --check src tests scripts
.venv/bin/pytest tests/unit -v
DBR_INTEGRATION=1 .venv/bin/pytest tests/integration -m 'not restart' -v -s
DBR_INTEGRATION=1 DBR_RESTART=1 .venv/bin/pytest tests/integration -v -s
bash scripts/run_phase1_demo.sh
.venv/bin/python scripts/check_secrets.py
```

Integration tests are opt-in and fail if an opted-in destination cannot be verified. They
never silently fall back to another database. The fixture checks Docker identity, connects
to the expected private database marker, verifies the exact test database name, and then
uses bootstrap administration to truncate only accounts/transfers/ledger in that database.
One suite at a time is supported. The application database is never reset by these tests.

Eight-thread workload scenarios use a barrier with a timeout, not timing sleeps. The barrier
alone does not prove contention. The corrective `test_contention.py` cases hold the first
application transaction after all writes and observe the second PID blocked by the first
using `pg_blocking_pids`. Same-UUID cases additionally require an ungranted advisory lock.
Only then is the first transaction released to commit or deliberately roll back before COMMIT.
Cases cover replay, conflicting UUID payloads, rollback followed by a waiting requester,
opposing transfers and insufficient combined funds. Independent expected balances, complete
UUID sets and exact signed ledger legs are asserted, in addition to the integrity report.
An additional deterministic lock test holds an account row, observes the worker's actual
PostgreSQL `Lock` wait through `pg_stat_activity`, releases the lock, and verifies completion.
Its deadline bounds a failed wait; elapsed time is not the correctness condition.

TX-03 injects a Python exception after the balance and transfer writes, before ledger
insertion/COMMIT. This is an application rollback test, not a server crash experiment.
At the Phase 1 checkpoint, ambiguous COMMIT tests used driver doubles; no actual connection
interruption or Phase 2 experiment had been performed. Explicit server rollback errors and connection-loss errors are
classified separately in unit tests. `40003`, `08007`, missing SQLSTATE and Ctrl-C during
COMMIT return uncertainty with the original UUID. The lost-ACK/replay case models storage
in memory; it does not claim a real PostgreSQL commit. Pre-COMMIT interrupts propagate after
rollback; `SystemExit` is not swallowed by the COMMIT handler.

The restart opt-out is a collection-time `skipif`, before any database fixture. A subprocess
unit regression installs a guard that fails if either `lab_config` or `db` is requested.
The corrective execution also selects the real skipped restart test and compares both
database snapshots and the container before/after. This skip is not counted as a pass.

Integrity regressions use session-local temporary tables in the verified test database.
They independently model missing debit/credit, wrong amount, swapped accounts, conserved-total
balance tampering, negative balance and BIGINT boundaries. No persistent constraint is removed
and no persistent ledger is corrupted. A real-schema negative write is separately rejected
by its CHECK; the near-BIGINT successful transfer drains the source exactly to zero.

| Scenario | Assertions |
| --- | --- |
| TX-01 | 12345-cent transfer; balances 87655/112345; total 1000000; one transfer/two legs |
| TX-02 | Insufficient funds rejected; full account, transfer and ledger snapshot unchanged |
| TX-03 | Exception after writes; full snapshot unchanged after rollback |
| TX-04 | Exact retry replayed; changed amount/direction/destination conflict; no second debit |
| TX-05 | Eight competing 30000-cent debits: three committed/five rejected; source 10000 |
| TX-05 | Eight opposing-direction transfers: all committed; balances return to 100000 each |
| TX-05 | Database lock wait observed; commit follows lock release; integrity preserved |
| UUID concurrency | Eight identical requests: one commit/seven replays; conflicts: one winner |
| Seed | Repeated calls preserve all existing rows, timestamps and completed transfers |
| Overflow | Destination at BIGINT maximum rejects a one-cent credit without any changes |
| Permissions | Nine disallowed operations fail as restricted application role |
| Integrity regressions | Independent temporary synthetic violations; real CHECK rejection |
| Restart | Graceful stop/start; exact snapshots, same container/volume/cluster ID |

Original implementation suites (historical): **53 unit tests passed in 0.16s** and **28 integration tests
passed in 11.92s**, with zero failed/skipped tests in these final runs.
Full output: [unit-final.txt](evidence/sanitized/unit-final.txt) and
[integration-final.txt](evidence/sanitized/integration-final.txt). Timings are observations of
these specific runs, not performance claims. TX-01 through TX-05 all passed.

## Fresh reproducibility validation — 2026-10-24 UTC

Identity verification now supports an explicitly selected independent lab without changing
secure defaults. Because configuration, connection markers and restart targeting changed,
the affected suites were rerun: **88 unit tests passed in 0.65s** and **42 integration tests
passed in 19.30s**, zero failures/skips. The additional 25 unit cases cover configured
project/volume identity, invalid names, wrong container labels/image/endpoint/mount/socket,
wrong volume labels, database-marker mismatches and private-file selection.

All 42 integration cases used the new `dbresilience_fresh_phase1_20261024` cluster and its
exclusive `dbresilience_test`. Its application database was also unchanged by the integration
suite, including the suite's normal restart. Neither original database was reset or restarted.
The standalone clean validator separately created a missing volume, verified empty tables,
seeded, transferred/replayed, rejected insufficient funds and compared full restart snapshots.
The [fresh report](phase1-reproducibility-report.md) and
[procedure](fresh-install.md) explain identity checks and the recorded evidence.

A repeated fresh-bootstrap attempt was intentionally rejected before any startup operation
because the independent container already existed. Its exit 1 is expected safety evidence,
not a failed integration case. Initial sandbox Docker denial and an unused-import Ruff
failure are retained; the approved retry and corrected lint passed. No evidence was overwritten.

## Corrective audit execution — 2026-10-24 UTC

The corrected suites ran locally on CPython 3.14.8 / PostgreSQL 18.6:

- Unit: **63 passed in 0.71s**, zero failed/skipped.
- Integration: **42 passed in 18.72s**, zero failed/skipped, including normal restart.
- Separate opt-out verification: **1 skipped in 0.05s**, with unchanged application/test
  snapshots and container ID. This is deliberate skip evidence, not a passed integration case.
- Ruff check passed; format check reported 19 files already formatted; shell syntax passed.
- `pip check` and offline hash-locked CPython 3.14 resolution (`--dry-run`) passed. This
  did not install packages and does not validate Python 3.12/3.13 or a fresh installation.

New cases are included in the suite counts, not added again: five forced-contention scenarios,
eight session-local integrity states, real negative CHECK rejection and exact BIGINT transfer;
unit coverage adds unknown SQLSTATEs, interrupt boundaries, simulated ACK loss/replay and skip
ordering. The former persistent-corruption test was replaced with independent temporary states.

Full current output and exact command argv/exit codes are in
[corrective evidence](evidence/sanitized/corrections/commands.jsonl),
[unit output](evidence/sanitized/corrections/unit-final.txt), and
[integration output](evidence/sanitized/corrections/integration-final.txt).
The authorized restart preserved complete snapshots with hash
`b7d3cbb7bad12c60ebc814a6a00356628dc4ed3d9c4f7e7de2f256d47fe8accf`.
The application snapshot stayed
`81d729ddec247caf0ccb7437a2b73c7738042eee5ebdcb3b8d7ffdf5a2a1007e`
throughout the corrective work; cluster identifier remained `7700042295218901035`.

The initial corrective preflight was blocked by sandbox Docker access and failed closed
before mutations. The approved read-only retry succeeded. No failing test run was omitted.

## Original execution history

The restart snapshot SHA-256 was
`6413056e59cf3d470bdca6818685124dec9d68459982e1bb24d3da37ec23267e`;
the cluster identifier remained `7700042295218901035`. The application demo transfer
also matched its original pre-restart record exactly; see
[application-persistence.json](evidence/application-persistence.json).

Raw evidence, including initial failed attempts, is in [evidence](evidence).
The initial unit run passed 42 tests. The first integration attempt had **26 errors**
and one deselected restart test due to unpublished host connectivity. Its driver trace
was sanitized and the application password rotated. A corrected intermediate run passed
43 unit tests and 27 integration tests, including restart. Final expanded-run results
are recorded in the final unit/integration logs linked above; intermediate counts are not added
to final counts. No skipped test is interpreted as passing.

The runtime evidence captures actual PostgreSQL version, data directory, role and
durability settings. These observations support normal commit/restart claims; they do
not prove resilience to host power loss, kernel/storage faults or future-phase scenarios.

Evidence files contain actual terminal/JSON output with no fabricated timestamps or
metrics. Schema and transfer state snapshots include timestamps and are compared exactly;
their SHA-256 is a compact evidence identifier, not an independent durability proof.


## Phase 2 verification

Phase 2 results and full output are linked in [the current report](phase2-report.md).
Run only one database scenario/suite at a time. Ordinary `pytest` never opts into faults.
Unit tests cover phase/target rejection, immutable identity changes, Docker failures,
read-only WAL queries, evidence status/hash recording, exact reference-model failures,
recovery targeting and early skip behavior. Existing unknown-COMMIT unit cases remain
simulations; actual client/container experiments are separate.

```bash
.venv/bin/ruff check src tests scripts
.venv/bin/ruff format --check src tests scripts
.venv/bin/pytest tests/unit -v
DBR_ENV_FILE=.local/phase2/.env DBR_PHASE2_TESTS=1 .venv/bin/pytest tests/phase2 -v
DBR_ENV_FILE=.local/phase2/.env DBR_INTEGRATION=1 DBR_RESTART=1 \
  .venv/bin/pytest tests/integration -v
```

The integration command resets only `dbresilience_test` of the enrolled **Phase 2** cluster
and normally restarts that new container. The two protected Phase 1 instances are excluded.
Non-destructive Phase 2 tests append synthetic transfers to its application database.
The separately gated crash group runs **four** container kill/recovery cycles (two scenarios,
two repeats). Obtain approval for that exact scope and enrolled identities first:

```bash
DBR_ENV_FILE=.local/phase2/.env DBR_CRASH_TESTS=1 \
DBR_CRASH_CONTAINER_ID='<ENROLLED_CONTAINER_ID>' \
DBR_CRASH_CLUSTER_ID='<ENROLLED_CLUSTER_ID>' \
  .venv/bin/pytest tests/crash -v -s -x
```

`-x` prevents another case after failure. The collection-time skip precedes configuration
loading; a subprocess regression fails if an opted-out crash case requests configuration.
No test discovers and adopts an arbitrary PostgreSQL endpoint. No protected Phase 1 database
is truncated, started or restarted for Phase 2 validation.


## Historical Phase 2 corrective verification

The [corrective report](phase2-corrective-report.md) records the current safe suite and all
intermediate failures. Run from the project root with the existing pinned environment:

```bash
DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 \
  .venv/bin/pytest tests/unit -q --basetemp=.local/phase2-corrections/new-empty-test-directory
.venv/bin/ruff check src scripts tests
.venv/bin/ruff format --check src scripts tests
bash -n infra/postgres/phase2-bootstrap.sh
```

Choose a new empty temporary directory for each run; pytest owns its temporary contents.
The final executed suite passed **320 unit cases**, with zero failures, warnings or skips.
This includes the existing 151 cases and 169 new regressions: 76 authorization/bootstrap,
18 evidence-publication, 26 deadlines/lifecycle, and 49 taxonomy/privacy/path cases.
Unit tests forbid live Docker/PostgreSQL access and actual experiment-client launch unless
explicitly replaced with an isolated fake. No destructive-test opt-in is enabled.

Publication tests cover summary/hash/result failure, invalid/partial artifacts, existing
files, repeated finalization, original-exception preservation and post-publication temporary
cleanup errors. Lifecycle tests use deterministic clocks, fake children and IPC; they prove
late-success rejection, remaining budgets, explicit timeout reporting and bounded cleanup.
Private-path tests exercise symlinks, parent replacement, permissions, ownership and exclusive
file creation in synthetic directories. Command metadata tests use synthetic credential values
in DSN, header and assignment form, plus private paths; one harmless Python echo validates
recorder output.

An attempted local socket round-trip was denied by the execution sandbox. Its failing capture
is retained; the final protocol round-trip test uses in-memory socket fakes. Real IPC/native
SQL/Compose startup behavior after these changes has not been validated. The 42 Phase 1
integration, three Phase 2 client/WAL and four crash cases are **NOT RUN** during correction.
They require authorization for their respective database changes, restart or exact SIGKILL
target/cycle count. Historical integration passes do not substitute for those checks.

## Standalone runtime preparation and correction history

The [runtime validation harness](runtime-validation.md) is prepared for separate review only.
It covers native query deadline expiration/connection cleanup, real empty IPC receive, and
the existing bounded cleanup of one finite, explicitly owned helper. It is outside pytest
discovery and requires explicit CLI opt-in and exact reviewed target identities. No real
harness run is implied by its isolated unit coverage. Helper-targeted SIGKILL must never be
confused with permission to signal PostgreSQL or a container. Timeout supervision may also
terminate its own diagnostic CLI subprocesses, as documented in the runtime guide. No real
runtime tests were
executed during harness preparation; production transaction and safety code is unchanged.

The subsequent harness audit identified T-01 through T-04: missing measured upper bounds,
ambiguous timeout attribution, session identity gaps and incomplete signal-scope wording.
Corrections are confined to the standalone harness and its isolated regressions. The
[runtime guide](runtime-validation.md) defines 0.275s SQL, 0.110s IPC and 5.050s cleanup
acceptance maxima, pinned native/controller timeout attribution, same-session identity
checks with a privileged backend witness, PID/start-time evidence and complete subprocess
signal scope. These are prepared assertions, not new real PostgreSQL or signal results.

Nine targeted regression cases were replayed with mocks against an unchanged private copy
of the original harness: all nine failed with DID NOT RAISE, demonstrating acceptance of
the original faulty cases. Those expected-red failures are not counted as passes. The
corrected final safe suite passed 385 cases (346 prior plus 39 additional cases); final command
logs remain private under `.local/phase2-runtime-validation/`. Generic resets, unrelated
server cancellation, forged causes, late completion, substituted sessions/processes and
ledger inconsistencies are covered without live Docker, SQL, sockets or signals.

An isolated contract test also exercised the installed C waiter using a finite synthetic
generator, ignored descriptor -1 and timeout zero: it raised `_WaitTimeout` without any
valid I/O resource, socket, database or child process. This is dependency-contract evidence,
not real PostgreSQL timeout evidence.

## Authorized post-reboot runtime validation — 2026-10-26 UTC

The [reviewed harness](runtime-validation.md) executed exactly once at commit
`52e7cf985fda7a1da9737cce721743adbd25d98b`: all three probe groups passed with exit 0.
SQL, empty IPC and owned-client cleanup durations were respectively
0.2504850909990637s, 0.1004808840007172s and 3.0083189619999757s. No tolerance changed.
Only the finite owned helper was experimentally signaled; PostgreSQL was not signaled or
restarted. Both financial database snapshots were preserved. The enrolled container's
separately approved initial start after host reboot is not a crash experiment.

New safe unit execution: **385 passed in 1.86s, zero failed/skipped**. Ruff check passed;
format check reported 45 files already formatted. All 45 Python files parsed, four Bash
syntax checks and pip check passed. Destructive opt-ins remained zero. The suite used
`pytest tests/unit -q -p no:cacheprovider` and a new private basetemp/JUnit path.
See [actual output](evidence/phase2-runtime-closure/unit-output.txt),
[provenance](evidence/phase2-runtime-closure/README.md) and the
[acceptance matrix](phase2-closure.md#acceptance-matrix).

Separately preserved Gate B evidence records 41 financial regressions in 6.04s and individual
WAL-01/CR-01/CR-03 executions. Their 21 recorded source hashes per scenario matched
implementation files at the published closure revision `3808f78`. They were not rerun during
audit remediation, which changes injector authorization and the preservation verifier.
Historical four CR-02/CR-LOAD recovery cycles
predate the runtime corrections and do not validate the corrected crash/recovery path.
Do not sum repeated unit runs, manual scenario groups and historical cases into one test count.

## Pre-PR audit remediation verification

See the [correction record](phase2-audit-remediation.md) and
[new safe evidence](evidence/phase2-audit-remediation/README.md). Direct injector authorization
and immutable-baseline preservation regressions use mocks and temporary files only. The
complete unit suite runs with all destructive opt-ins disabled; no live verifier, runtime
harness, PostgreSQL integration or Docker lifecycle check is part of this remediation.
Sustained load at failure, the current corrected crash runtime and fresh corrected bootstrap
remain NOT VERIFIED. The proposed sustained-load experiment is not an executed test.
