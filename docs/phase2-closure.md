# Phase 2 technical closure

Recorded validation date: 2026-10-26 UTC. Its assessment was **PASS WITH DOCUMENTED
LIMITATIONS** for the stated local process/container observations. The closure was published
in `3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`. The subsequent independent audit required
AUD-01 through AUD-05 remediation; see the [current correction record](phase2-audit-remediation.md).
Current corrected crash recovery, sustained load at failure and fresh corrected bootstrap
remain NOT VERIFIED. This historical run is not their unconditional requalification.

Branch: `Fase_2`. Executed revision: `52e7cf985fda7a1da9737cce721743adbd25d98b`, then equal
to the local tracking reference. Protected `main` was and remains
`a390c8da9a31dd3f1871b637493d6f59d1545195`. The validation's initial working tree/index were
clean. That closure session changed documentation and derived evidence only, with no code,
SQL, tests, dependency, Compose configuration or historical capture changes. It did not stage,
commit, push, merge, create a PR or implement Phase 3; the later documentation commit is
identified above. The audit-remediation working tree starts at that published closure commit.

## Evidence boundaries

| Reference | Evidence | Interpretation |
| --- | --- | --- |
| R | [Runtime summary](evidence/phase2-runtime-closure/summary.json), [provenance](evidence/phase2-runtime-closure/provenance.json) | New one-shot real SQL/IPC/helper validation; raw observations remain private |
| U | [Unit output](evidence/phase2-runtime-closure/unit-output.txt) | New 385 safe unit cases; no real database/fault invocation |
| B | Gate B private run `20261025T191000Z-gate-b-ec3e2e9e414f4ef1bf0e405e1f112313` | Earlier 41 financial regressions and three separately executed WAL/client scenarios on corrected runtime |
| H | [Historical Phase 2 report](phase2-report.md#historical-initial-execution), [run records](evidence/phase2/runs) | Original two CR-02/two CR-LOAD cycles and repeated observations, before runtime corrections |
| C | [Corrective report](phase2-corrective-report.md), [isolated evidence](evidence/phase2-corrections/README.md) | Seven audit fixes, mocked/adversarial regressions and original failures |
| P | Private post-reboot `preflight.json`, `readiness-baseline.json`, `preservation-after.json` | Authenticated before/after snapshots, resource metadata and startup records |

Private B/P/R originals are under ignored `.local/phase2-runtime-validation/`; exact paths
and raw hashes are identified in R's provenance. They require authorized local auditor access.
Public summaries are explicitly derivatives, not unaltered raw terminal or Docker captures.
The [closure checksum manifest](evidence/phase2-runtime-closure/public-files.sha256) preserves
the 399-entry snapshot published at `3808f78`. The [remediation manifest](evidence/phase2-audit-remediation/README.md)
covers the current public selection without changing earlier inventories. Historical 334/390-entry
manifests verify against their recorded Git snapshots; all 100 historical run artifacts
and 40 Phase 1 sanitized derivatives still match their hashes.

## Post-reboot recovery and verified target

Arch Linux x86_64, kernel 7.2.11-arch1-1, Bash, CPython 3.14.8, psycopg/binary 3.3.6,
pytest 9.1.1, Ruff 0.17.2, Git 2.56.0, pip 26.2.1, Docker Engine/client 29.9.2 and
Compose 5.6.1 were available. pip check found no broken requirements. No dependency was
installed/upgraded and the virtual environment was retained. Docker was already active;
no service start/restart/enable, permission or group change was performed.

The experiment container was exited with code 0. Static labels, image, mounts, endpoint,
enrollment and full volume metadata matched Gate B. Port 55434 was free, no duplicate
container or active harness/client was found, and no previous `runtime-probes-*` run existed.
Private configuration was a current-user-owned regular mode-0600 file, ignored by Git.

After new explicit approval, one `docker start` targeted only this enrolled full ID:

```text
f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851
```

| Resource | Verified identity |
| --- | --- |
| Project / service | `dbresilience_phase2_crash` / `postgres` |
| Container | `dbresilience_phase2_crash-postgres-1` |
| Persistent volume | `dbresilience_phase2_crash_pgdata` |
| Network / endpoint | `dbresilience_phase2_crash_lab` / `127.0.0.1:55434` |
| Image | `postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc` |
| Cluster | `7700426461194825772` |
| Mount / PGDATA | `/var/lib/postgresql` / `/var/lib/postgresql/18/docker` |
| Durability | `fsync=on`, `synchronous_commit=on`, `full_page_writes=on`, `wal_level=replica` |

Startup command exited 0 in 0.493026479s; this is command latency, not readiness/RTO.
Postmaster start was `2026-10-26 02:56:27.860655+00:00`. Health and authenticated readiness
were established with bounded inspection. PostgreSQL reported 18.6; expected databases,
schema, application/admin roles and private marker were verified. The application role
retains no superuser, role/database-creation, replication or bypass-RLS privilege.
This authorized initial startup is not a crash experiment or permission for another restart.

## Actual one-shot runtime execution

The exact command was:

```bash
PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 \
DBR_INTEGRATION=0 DBR_PHASE2_TESTS=0 DBR_RESTART=0 DBR_CRASH_TESTS=0 \
.venv/bin/python scripts/check_phase2_runtime.py \
  --env-file .local/phase2/.env \
  --container-id f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851 \
  --cluster-id 7700426461194825772 --execute
```

Exactly one invocation ran from `02:58:40.108056` to `02:58:47.455674` UTC, exit 0.
Run ID: `runtime-probes-76e4d80bdb6144608a8395231cd4697a`. All three probe groups passed.
No retry occurred, including after the subsequent documentation-session interruption.

| Probe | Nominal / maximum seconds | Measured seconds | Actual proof |
| --- | --- | ---: | --- |
| `SELECT pg_sleep(2)` | 0.250 / 0.275 | 0.2504850909990637 | `_WaitTimeout`, no SQLSTATE, pinned native timeout attribution, closed connection |
| Real empty IPC receive | 0.100 / 0.110 | 0.1004808840007172 | Real initial JSON frame matched; open peer supplied no second frame; DeadlineExpired |
| Owned helper cleanup | 5.000 / 5.050 | 3.0083189619999757 | Fixed helper PID 48469, original Popen ownership, released/reaped, exit -9 |

SQL authenticated as dbresilience_app in dbresilience_test. Same-session marker and role
checks plus an authenticated admin witness bound the connection to the enrolled cluster.
Original backend PID 546, start `2026-10-26 02:58:41.134591+00:00`, database OID 16387
was observed still present, then absent. Connection closure was mandatory; PID disappearance
alone was not used as proof. The backend finished/disappeared after the disconnected client;
no backend termination/cancellation command was issued.

Helper handshake checks bind its PID, parent, fixed command, nonce, ignored TERM and watchdog.
The reviewed cleanup path sends cooperative abort, TERM and then KILL if needed. Exit -9
confirms helper SIGKILL; exact signal syscall timestamps were not independently traced.
There is no database/Docker code or credential in the helper. Only the owned helper was
experimentally signaled. Existing diagnostic supervision may separately clean up its own
Git/Docker CLI children; it cannot select PostgreSQL, containers, arbitrary PIDs or groups.
No orphaned experiment process remained. Socket closure follows finally and normal process exit.

All five required artifacts verify, including before/after snapshots and empty helper stderr.
The prepared manifest precedes the final result by file timestamp and code publication order;
there is no failure marker or partial temporary artifact. No historical output was overwritten.

```text
Harness SHA-256: f91f51c0e0afd44e5d2bb863adec68159316a0b6423472318a1ae5086ac68ee4
Result SHA-256:  aa4e1d2fc9f5556d5b26dcd3d96320834a7797ac93959677bd820228ac65aa9e
```

## Financial and resource preservation

Ordered full-row snapshots use the existing canonical json_text/snapshot_hash procedure.
Application/test before and after bytes are equal, not merely equal counts. Application
state also equals Gate B, including timestamps. In-memory reference checks found no negative
balance, duplicate effect, incorrect signed ledger pair or account/ledger discrepancy.

| Database | Accounts / transfers / ledger | Total cents | Before = after SHA-256 |
| --- | --- | ---: | --- |
| dbresilience | 10 / 60 / 120 | 1000000 | `20d62b03cb62f5d3b2895e777e00e70523d614d8e64137612c340489515ec097` |
| dbresilience_test | 10 / 1 / 2 | 1000000 | `1c18516ed6a65752ae39cc7b1defa32ed82ccb687d79493fac4c41d1976c3d0e` |

Container and postmaster start times did not change during validation. Target/cluster and
full persistent-volume metadata remained equal; no forbidden lifecycle event was observed.
Docker event retention is finite, so this is complemented by start-time/identity comparisons,
not claimed as a complete host audit. Both protected Phase 1 labs stayed exited with exact
metadata equality before/after this session. Their SQL was NOT RUN; stopped-volume contents
were not opened. No TRUNCATE, seed/reset, financial DML, checkpoint, WAL reset, server signal,
Compose lifecycle operation or resource deletion was performed.

## Verification and audit finding disposition

At the recorded closure, **385 unit tests passed in 1.86s; 0 failed, 0 skipped**. Ruff passed,
45 files were already formatted, 45 Python files parsed, four Bash syntax checks passed,
and pip check passed. Unit isolation guards deny live database/infrastructure/helper launch.
Gate B's earlier 41 cases passed in 6.04s; WAL-01/CR-01/CR-03 ran individually, not as three
new pytest cases. Their 21 executed-source hashes each matched the implementation at
`3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`; later injector authorization edits are unit-verified
in the remediation record and do not retroactively change those execution hashes.
Four historical server-crash cycles were not repeated and are not part of the new unit total.

| Finding | Root cause and correction | Regression / real evidence | Final status and boundary |
| --- | --- | --- | --- |
| H-01 | Unknown scenario fallthrough; imported API now allowlists before access and independently gates faults | authorization/bootstrap unit spies; inspected API | FIXED; corrected destructive execution not run |
| H-02 | Partial Compose checks; full fail-closed model and validated stdin startup | adversarial model units; real current renderer accepted read-only | PARTIALLY VERIFIED; fresh corrected bootstrap/start NOT RUN |
| M-01 | Premature passed publication; exclusive atomic files, hash verification, final marker last | finalization failure units; B and R complete manifests | FIXED; publication fault cases remain isolated simulations |
| M-02 | Unbounded waits/cleanup; monotonic budgets, native driver, bounded owned clients/IPC | deadline units, B real clients, R real waits/cleanup | FIXED for exercised paths; revised server recovery budget not reexecuted |
| M-03 | Mixed observer knowledge; explicit client/supervisor/COMMIT/ACK/reconciled-effect fields | outcome units; B CR-01/CR-03 schema-2 observations | FIXED; true server-to-driver ACK loss unproven |
| L-01 | Raw public argv; structured redaction and private originals | synthetic option/DSN/path regressions, public scans | FIXED within documented scoped redaction limits |
| L-02 | Creation before parent checks; pinned no-follow owned descriptors/exclusive files | filesystem attack units; R actual private output creation | FIXED; hostile same-user administration excluded |
| T-01 | Late errors could pass; measured upper bounds | deterministic late-result negatives; R measured 0.250485/0.100481/3.008319s | FIXED; one scheduling sample, not hard real-time |
| T-02 | Generic OperationalError accepted; pinned/traceable attribution only | reset/cancel/generic-error negatives; R native `_WaitTimeout` | FIXED for pinned driver; other causes fail closed |
| T-03 | New SQL sessions lacked cluster checks; same-session identity and admin witness | substitution/privilege negatives; B/P/R identities and PID/start evidence | FIXED; cross-Docker/SQL host-admin TOCTOU remains |
| T-04 | Incomplete signal-scope statement; full owned-process scope and original-Popen checks | substituted-process negatives; R helper reaped -9, no orphans | FIXED; no independent syscall signal trace |

Correction source/tests are listed in the [corrective report](phase2-corrective-report.md)
and [runtime guide](runtime-validation.md). No unit simulation is presented as a real commit
or real crash. Historical CR-03 observer labels are not silently rewritten.

## Acceptance matrix

PASS WITH LIMITATIONS means the stated observation is valid within its evidence boundary;
it does not claim an unexecuted current-runtime path passed. References are defined above.

| ID | Criterion | Assessment | Evidence and limit |
| --- | --- | --- | --- |
| A | Isolated PostgreSQL laboratory | PASS | P/R exact existing resource, marker, cluster and loopback |
| B | WAL inspection | PASS | B/H supported read-only observations at their recorded revisions |
| C | LSN interpretation | PASS | B/H and WAL guide: successive cluster-wide positions, not exact transfer costs |
| D | Durability configuration | PASS | P fsync/synchronous_commit/full_page_writes on; wal_level replica |
| E | Normal client termination | PASS | B CR-01 graceful pre-COMMIT exit and unchanged snapshot |
| F | Abrupt client termination | PASS | B CR-01 owned os._exit; R helper signal scope is distinct |
| G | Transaction rollback | PASS | B 41 financial cases and CR-01 full-row equality |
| H | Previously acknowledged COMMIT persistence | PASS WITH LIMITATIONS | VERIFIED within H crash snapshots and P retained application; latest crash path not repeated |
| I | Historical PostgreSQL crash recovery | PASS WITH LIMITATIONS | H two authorized CR-02 cycles at the pre-correction revision |
| I-current | Current corrected crash/recovery runtime | NOT VERIFIED | No corrected-path CR-02/CR-LOAD execution |
| J | Concurrent open transactions at failure | PASS WITH LIMITATIONS | VERIFIED within H two bounded CR-LOAD cycles; workers held before COMMIT |
| J-sustained | Sustained arrival and COMMIT activity during failure | NOT VERIFIED | Both workers stop at the pre-COMMIT gate; the separate proposal is not executed |
| K | UUID idempotency | PASS | B same-key regression/reconciliation and exact ledger state |
| L | COMMIT uncertainty | PASS WITH LIMITATIONS | B CR-03 driver ACK before caller response loss; genuine server ACK loss NOT VERIFIED |
| M | Ledger integrity | PASS | B/P/R exact legs, balance reconciliation, conserved totals |
| N | Fault-injector isolation | PASS WITH LIMITATIONS | C/U adversarial rejection, P identity; revised destructive path NOT RUN |
| O | Compose bootstrap safety | PASS WITH LIMITATIONS | C/U full model, actual renderer accepted; corrected fresh startup NOT RUN |
| O-clean | Fresh corrected bootstrap in a new verified laboratory | NOT VERIFIED | No clean corrected startup; existing resources must be preserved |
| P | Evidence finalization | PASS | C failure regressions; B/R verified completed manifests/result ordering |
| Q | Real SQL deadlines | PASS | R 0.2504850909990637s below 0.275s |
| R | Timeout attribution | PASS | R native `_WaitTimeout`, closed connection, backend fingerprint gone |
| S | Real IPC deadlines | PASS | R actual frame then empty open-peer receive, 0.1004808840007172s |
| T | Bounded client cleanup | PASS | R owned helper 3.0083189619999757s, exit -9, reaped |
| U | Application DB preservation | PASS | P before/after/Gate B exact canonical hash equality |
| V | Protected Phase 1 preservation | PASS WITH LIMITATIONS | P exact stopped-resource metadata; protected SQL comparison NOT RUN |
| W | Documentation/reproduction | PASS WITH LIMITATIONS | Current commands/provenance/manifests; private auditor artifacts required for full local audit; Python 3.12/3.13 unverified |
| X | Git/publication hygiene | PASS WITH LIMITATIONS | Closure published at 3808f78; main unchanged; remediation publication/PR need separate approval |

Physical power loss, disk/storage failure, genuine PostgreSQL-to-driver lost ACK, live
pg_waldump analysis and Python 3.12/3.13 remain NOT VERIFIED. The host reboot was an
environment-recovery event, not an instrumented power-loss experiment. No hostile concurrent
host/Docker administrator guarantee exists. No RPO/RTO or throughput result is inferred.
Latest server-crash/recovery requalification is an explicit outstanding gate for unconditional
acceptance and requires a new target-specific authorization. No extra crash was performed.

## Historical closure release proposal

The proposal below describes the closure session before its later publication at `3808f78`.
Current proposed remediation files and the separate approval boundary are in the correction record.

Only the reviewed documentation/public derivatives/current manifest belong in this closure
commit; raw `.local` evidence, credentials and receipts remain excluded. The repository
license is still undecided. Exact pending paths and diff statistics are in the private
release audit. No automatic staging or publication is part of validation.

Suggested commit: `test: finalize Phase 2 runtime and recovery validation`.
Proposed PR: base `main`, head `Fase_2`, title
`feat: complete Phase 2 WAL inspection and crash consistency`.
A complete draft is retained privately; PR creation, commit, push and merge each require
explicit approval. Stop for external review. Phase 3 has not started.
