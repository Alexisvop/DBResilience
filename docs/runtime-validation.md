# Phase 2 real-runtime regression harness

Status: **PASSED once on 2026-10-26 UTC**, under explicit execution and owned-helper
signal authorization. See the [closure report](phase2-closure.md) and
[sanitized observations](evidence/phase2-runtime-closure/summary.json).
Every subsequent execution requires new authorization. The [harness](../scripts/check_phase2_runtime.py) is standalone,
outside pytest discovery. Its [unit regressions](../tests/unit/test_runtime_harness.py)
use mocks and deterministic clocks; their success is not real timeout or signal evidence.
Harness preparation did not change the production transaction, connection, IPC, cleanup or
target-guard modules. Subsequent [audit remediation](phase2-audit-remediation.md) tightens
direct injector authorization; it does not rerun this historical harness or server recovery.

## Scope and explicit authorization

Without `--execute`, rejection occurs before configuration, Docker, SQL or evidence access.
The exact reviewed container/cluster are mandatory; `Config.load(test=True)`, `check_config`
and `verify_target` retain all existing resource and marker checks. No SQL connection to the
application database is made. The expected Python runtime remains CPython 3.14; 3.12/3.13 are
unverified. Native timeout attribution requires the pinned psycopg **3.3.6**.

The exact authorized command executed once from the project root was:

```bash
PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 \
DBR_INTEGRATION=0 DBR_PHASE2_TESTS=0 DBR_RESTART=0 DBR_CRASH_TESTS=0 \
  .venv/bin/python scripts/check_phase2_runtime.py \
    --env-file .local/phase2/.env \
    --container-id f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851 \
    --cluster-id 7700426461194825772 \
    --execute
```

It ran three probe groups covering
query timeout, connection cleanup, IPC and owned-child cleanup. It does not authorize a
PostgreSQL signal, container stop/restart, resource creation/deletion or financial write.
Future approval must include the complete owned-subprocess signal scope documented below.

## T-01: measured completion bounds

The previous harness required an expired deadline but could accept a much later error or
cleanup return. Every measured stage now records monotonic start, nominal absolute deadline,
completion, elapsed duration, tolerance, maximum duration, deadline expiration, outcome and
`deadline_met`. That last field means completion inside the acceptable upper bound, not
completion before the nominal timer expiration (which is expected for timeout probes).

| Stage | Nominal budget | Scheduling allowance | Maximum accepted duration |
| --- | ---: | ---: | ---: |
| Native SQL wait | 0.250s | 0.025s | 0.275s |
| Empty IPC receive | 0.100s | 0.010s | 0.110s |
| Owned-client cleanup | 5.000s | 0.050s | 5.050s |

These are explicit engineering acceptance envelopes, not measured host performance or
hard real-time promises. The short waits allow 10% for scheduling/measurement overhead;
cleanup allows 1%. Load or scheduler delay beyond that envelope makes the measurement
**inconclusive**, never passed. The original exception remains the chained cause. Late
SQL (1s), IPC (0.5s), cleanup (8s), and just-over-boundary completions are negative unit cases.
A query returning normally, including after its deadline, cannot prove timeout expiration.

Operation deadlines remain applied to the native wait and IPC. SQL group: 30s including
identity checks and backend observation; each checked session: 20s; backend-disappearance
predicate: 5s. IPC group: 2s; owned-child group: 15s; actual cleanup retains its independent
5s budget. The helper watchdog is 12s, with a bounded 13s reap on error. Main operation: 120s;
cleanup/watchdog grace may extend error handling. Filesystem/process creation and kernel
stalls cannot be interrupted by a lexical deadline; no hard wall-clock guarantee is claimed.

## T-02: attributable timeout only

Installed psycopg 3.3.6 defines `errors._WaitTimeout` for expiration of its waiting functions.
The harness accepts this pinned internal type, or an OperationalError whose direct
`DeadlineExpired` context and traceback identify the project's actual `DeadlineConnection.wait`
conversion. A fabricated/unrelated deadline context without that code frame is insufficient.
In either case the selected controller deadline must actually have expired, the connection
must be closed and measured completion must be inside its acceptance bound.

Generic OperationalError, resets/disconnections, connection/cancellation timeouts from other
operations, and SQLSTATE **57014** do not prove this client query deadline. In particular,
server statement_timeout/cancellation is not relabeled as client timeout. Ambiguous origin
is inconclusive. The approved real run raised `_WaitTimeout` with no SQLSTATE, closed the
connection and completed in 0.2504850909990637s. This establishes the pinned native branch
for this run, not every possible driver failure. An unknown driver
behavior or dependency version fails closed rather than silently widening classification.
An isolated dependency-contract unit test passed the C waiter a finite synthetic generator,
ignored descriptor -1 and timeout zero; it raised `_WaitTimeout` without real I/O. This does
not execute the real PostgreSQL query-timeout path.
Private failure diagnostics preserve the exception chain with known credentials/prefixes
and personal paths redacted. They are labeled sanitized; no raw diagnostics are printed.

## T-03: session identity before workload

Every independent SQL stage uses `checked_session`: revalidate Docker/enrollment immediately
before dialing, pin loopback/port, require the native adapter, authenticate the exact database
and role, and begin REPEATABLE READ / READ ONLY. The same session checks actual database,
role, PostgreSQL 18.6, private marker match, backend PID/start time and database OID before
any workload SELECT. No workload is yielded when any check fails.

Administrative sessions read their own `pg_control_system()` cluster identifier and compare
it with the reviewed enrollment. An application session obtains no extra privilege: a
separately verified administrative session witnesses that application's PID, backend_start,
database OID/name and role in pg_stat_activity. Missing permissions or mismatched observations
are fatal; there is no weaker fallback. The already authenticated application connection is
then used for the stage. Host administrators concurrently replacing/rerouting services remain
a trust-boundary TOCTOU limitation; Docker and SQL cannot be inspected atomically. The witness
fingerprint narrows the window and rejects disagreements, not hostile host control.

This applies to the slow-query stage, each cleanup observer, every before/after financial
snapshot and final preservation. Cleanup evidence records the original backend fingerprint
and observer identity. A reused PID with a different backend_start/database OID is not the
original session. Closed connection evidence is also mandatory. Complete snapshots are
compared, and exact ledger/account invariants are checked in memory without new SQL writes.

SQL consists of metadata/identity SELECTs, read-only transactions, SELECT pg_sleep(2),
pg_stat_activity observations, and ordered accounts/transfers/ledger reads exclusively in
`dbresilience_test`. No seed, TRUNCATE, DDL, forced checkpoint or statistics reset occurs.

## T-04: complete signal scope and ownership

There are three existing owned-subprocess paths, not only the helper:

| Owner | Process that may receive a signal | Behavior |
| --- | --- | --- |
| Harness cleanup probe | Its one freshly created fixed Python helper | Existing cooperative abort, SIGTERM, then SIGKILL within cleanup budget |
| Helper watchdog | The helper itself | SIGALRM handler calls its own os._exit; it cannot target another PID |
| Existing `execution.run_command` supervision | Its own Git or Docker CLI subprocess used for read-only metadata | On timeout/interruption it may SIGKILL that Popen child and reap it within 2s; it does not signal Docker daemon/container/PostgreSQL |

No new executable signal path was added. The harness never calls the fault injector or a
Docker lifecycle command. Commands are not shells; no process-name matching, process-group
signal, arbitrary PID or external process selection is exposed. A future authorization
must cover cleanup of these owned diagnostic CLI subprocesses as well as the helper.

The helper receives no database/Docker credentials, only its socket, parent PID and nonce.
It ignores abort and SIGTERM, has a finite 10s wait and independent 12s watchdog. Parent
verification binds the original Popen reference, immutable expected argv, PID, creator,
existing internal ownership token and handshake. A substituted process reference is rejected
before cleanup; bounded fallback reaps only the original local Popen, without another signal.
Popen's child tracking/polling mitigates PID reuse; there is no pidfd or guarantee against
hostile same-user administration/concurrent external reaping. No global process-method
monkeypatch is used in the real harness. Construction-token access remains test-only.

## Evidence and observed behavior

New results use UUID directories under ignored `.local/phase2-runtime-validation/`, mode
0700 with mode-0600 files, source hashes, UTC times and a manifest. Result publication is
atomic and last, after preparation/hash checks. Failure remains failed/inconclusive with
its cause retained; never finalize an incomplete directory again in place. Previous Phase 1,
Phase 2, Gate A/B and preparation evidence is not rewritten.

The approved run used at most two transient database backends, one helper and a socket pair
at a time. The original delayed backend (PID 546, backend_start
`2026-10-26 02:58:41.134591+00:00`) remained visible briefly after client disconnect,
then disappeared under the verified observer. No backend cancellation signal was sent.

| Probe | Actual duration | Acceptance maximum | Result |
| --- | ---: | ---: | --- |
| Native SQL timeout | 0.2504850909990637s | 0.275s | passed; `_WaitTimeout`, closed connection, original backend gone |
| Empty real IPC receive | 0.1004808840007172s | 0.110s | passed; initial frame matched, open peer sent no second frame |
| Owned helper cleanup | 3.0083189619999757s | 5.050s | passed; PID 48469 reaped, exit -9 |

Run `runtime-probes-76e4d80bdb6144608a8395231cd4697a` executed source revision
`52e7cf985fda7a1da9737cce721743adbd25d98b`. Its five-artifact manifest verifies;
result SHA-256 is `aa4e1d2fc9f5556d5b26dcd3d96320834a7797ac93959677bd820228ac65aa9e`.
Test financial snapshots remained byte-identical. The helper's -9 exit demonstrates its
SIGKILL termination; cooperative/TERM escalation follows the reviewed implementation and
handshake, without an independent syscall-level signal trace. Both sockets close in finally,
and the harness process exited normally. No orphaned experiment client was found afterward.
Memory and scheduling behavior are not benchmarked, and these measurements are not hard
real-time guarantees. No server fault, database reset or new financial scenario ran.

## Recovery after a host reboot

Inspect Git, dependencies, Docker service and enrolled resources before acting. This run found
Docker already active; it did not start/restart/enable the service or alter group membership.
The enrolled PostgreSQL container was exited (0), with unchanged static identity and volume.
After separate approval, only `docker start` with its full enrolled ID was executed. Verify
health, authenticated cluster/roles/schema, marker, durability and canonical financial snapshots
before the harness. Never rerun bootstrap/Compose up as reboot recovery. Missing or changed
resources fail closed. Preserve any previous runtime-probes directory before considering a
new run; an interrupted attempt is not permission to repeat a helper signal experiment.
