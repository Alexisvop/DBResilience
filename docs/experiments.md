# Experiment catalog

## Scenario status (2026-12-05)

| ID | Status | Evidence |
| --- | --- | --- |
| TX-01–TX-05 | PASS (Phase 1) | [reproducibility report](phase1-reproducibility-report.md) |
| WAL-01 | PASS (Phase 2) | runs below; [closure](phase2-closure.md) |
| CR-01 | PASS (Phase 2) | [closure](phase2-closure.md) rows E/F/G |
| CR-02 | PASS WITH LIMITATIONS: historical pre-correction cycles only; corrected path NOT VERIFIED | [closure](phase2-closure.md) rows I/I-current |
| CR-03 | PASS WITH LIMITATIONS: caller-side ACK loss only; server-to-driver ACK loss NOT VERIFIED | [closure](phase2-closure.md) row L |
| CR-LOAD (sustained load at failure) | NOT VERIFIED | [proposal](phase2-sustained-load-proposal.md) |
| BK-01 | PASS (one run; first attempt failed safely on an invalid option, fixed) | [evidence](evidence/pitr/README.md), [backup and PITR](backup-and-pitr.md#verified-on-2026-12-05-milestone-2) |
| PITR-01 | PASS (one run): A included, B excluded; RPO 5 ACKed transfers / 0.254 s ACK window; RTO 9.75 s | [evidence](evidence/pitr/pitr01.json) |
| PITR-02 | PASS (second run; first marked failed by an over-strict criterion, see evidence) | [evidence](evidence/pitr/README.md#notes-for-the-reader) |
| ARCH-FAIL (visible archive failure) | PASS (one run, directory permissions) | [evidence](evidence/pitr/archive-fail.json) |
| REPL-01 | PASS (second run; first marked failed by a controller query bug, see evidence) | [evidence](evidence/replication/README.md), [replication and failover](replication-and-failover.md#verified-on-2026-12-05-milestone-3) |
| REPL-02 | PASS WITH LIMITATIONS (one run; the specification asks for repeatable measurements): fenced promotion to timeline 2, one writer; RPO 0/140 ACKed; RTO 4.86 s (controller-driven) | [evidence](evidence/replication/repl02.json) |
| REPL-03 | PASS (one run): promotion refused with the primary alive | [evidence](evidence/replication/repl03.json) |

Phase 3A defines [planned BK-01/PITR-01/PITR-02](phase3-architecture.md#target-semantics-and-planned-experiments)
and [RPO/RTO methodology](phase3-architecture.md#rporto-and-evidence-methodology).
The live experiments ran on 2026-12-05 in `dbresilience_pitr`; results and limits are in
[backup and PITR](backup-and-pitr.md). Timeline switch after promotion, `time`/`lsn` targets
and repeated measurements remain NOT VERIFIED.

Current evidence boundaries are in the [closure report](phase2-closure.md). The runs below
describe the original recorded experiments. Later Gate B WAL/client runs and the approved
standalone runtime probes retain private raw evidence with a
[public closure summary](evidence/phase2-runtime-closure/README.md). Historical server-crash
cycles were not repeated after runtime corrections.

Every run has a fresh UUID directory under `docs/evidence/phase2/runs/`. Status is one of
`passed`, `failed`, `skipped`, `inconclusive`; missing measurements are not zeros. The directory
contains initial context, timed events, full database snapshots, WAL observations, result JSON,
a readable summary and SHA-256 hashes. Recovery scenarios additionally retain the exact fault
command, logs and state before uncertain-request reconciliation. See the
[implementation and reproduction guide](wal-and-crash-recovery.md).

| Scenario | Controlled mechanism | Assertion and scope |
| --- | --- | --- |
| WAL-01 | Four acknowledged synthetic transfers, same-UUID retry, insufficient-funds rejection | LSN advances; exact balances, conserved total, UUID set and two ledger legs per transfer; rejection/replay leave snapshot unchanged |
| CR-01 | Separate owned child processes: pre-COMMIT interruption with rollback, then abrupt `os._exit(73)` | IPC reports two uncommitted ledger writes and no COMMIT; server confirms idle open transaction; other connection sees no changes; backend disappears and complete committed snapshot stays equal |
| CR-02 | Three acknowledged commits, authorized server-container SIGKILL, same-container start | Exact pre-crash snapshot survives; enrolled cluster/volume remain equal; recovery log markers and integrity verified |
| CR-03 | Owned client exits after driver COMMIT ACK but before supervisor response | Caller uncertainty reconciled with original UUID/payload; one logical transfer; explicitly not a server-to-driver lost-ACK reproduction |
| CR-LOAD | Two concurrent workers, ten acknowledged requests each, one final pre-COMMIT barrier per worker; authorized container kill | Two server-observed open transactions, exact committed snapshot recovery, classification of actual driver outcomes, same-UUID reconciliation and no duplicate debit |

The workload uses seed `20261024`, disjoint account pairs per worker and amounts 1–100 cents.
This avoids introducing a barrier while holding overlapping account locks. It proves concurrent
open transactions. Both workers wait before COMMIT when failure is requested; continuous
arrival and COMMIT activity during the crash are **NOT VERIFIED**. Phase 1 contention tests
separately prove blocking on shared account/UUID locks. Child readiness uses pipes with deadlines
and server state, never thread startup order or elapsed sleeps. Polling delays merely pace
predicate checks. Work is bounded to 22 initial requests per load run. Each final request is
retried with the same UUID after recovery, then replayed again to verify idempotency.

| CR-LOAD requirement | Evidence status |
| --- | --- |
| Concurrent open transactions at failure | VERIFIED within historical runs |
| Previously acknowledged commits preserved | VERIFIED within historical runs |
| Sustained transaction arrival and COMMIT activity during failure | NOT VERIFIED |
| Current corrected crash/recovery runtime | NOT VERIFIED |

The [sustained-load test proposal](phase2-sustained-load-proposal.md) is design only and
requires separate implementation review and target-specific execution authorization.

A load request released only after the server has been killed may produce `CommitUnknown` in
the client while the orchestrator knows COMMIT had not been sent before the crash. This is not
an invented lost-ACK event. Evidence distinguishes client classification from proven server state.
Recovery before retries must equal the complete snapshot containing the twenty acknowledged
requests. The final reference model includes the two later confirmed retries.

Each run records Git HEAD **and** whether the working tree is dirty plus executed-source hashes.
The original Phase 2 runs used uncommitted code; their Phase 1 Git SHA alone does not identify it.
UUIDs derive from the unique run ID and request index. Repeats retain the same amount seed and
scenario while using new idempotency keys, avoiding unintended replay of an earlier experiment.

`acknowledged_transfer_uuids` in final results includes successful reconciliation; timed events
and workload counts distinguish acknowledgements before failure from confirmations after it.
No application table is truncated between runs. Repeated scenarios append synthetic history.
Current test outcomes and per-run links are in [the Phase 2 report](phase2-report.md).


## Corrected record and execution semantics

Historical run JSON and logs are immutable schema-version-1 evidence. New schema-version-2
outcomes distinguish the client, supervisor, driver ACK and reconciled PostgreSQL effect;
see [the corrective contract](wal-and-crash-recovery.md#corrective-execution-contract).
CR-03 records `supervisor_observed_state=commit_ack_observed`, never an unknown outcome for
an observer that already received ACK evidence. CR-01 retains the client's original `unknown`
classification separately from subsequently proven rollback. Load retries record before-fault
observations and after-reconciliation effects separately, using the original UUID/payload.

Unsupported scenario names are rejected by the imported function before any database,
Docker or evidence access. Destructive names require explicit authorization and both enrolled
identities. Client lifecycle failures/timeouts prevent a successful result. Artifact publication
occurs only after client cleanup and evidence preparation. An incomplete publication is retained
for inspection and must not be retried in place.

At the corrective checkpoint, the session executed safe unit/filesystem tests only. The previous 42 regression,
three WAL/client and four crash cases were **NOT RUN** against the corrected implementation.
No current real crash, recovery timing, transfer count or new WAL measurement is claimed.
See [the corrective report](phase2-corrective-report.md) for actual verification.
