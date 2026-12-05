# WAL inspection and crash consistency

Phase 2 uses PostgreSQL's WAL and recovery implementation. It does not implement a WAL,
modify `pg_wal`/`pg_control`, disable `fsync`, take backups, or configure replication.
The protected Phase 1 labs are excluded. Results and exact artifacts are indexed in
[the Phase 2 report](phase2-report.md) and [experiments](experiments.md).

## What is observed

`python -m dbresilience.experiments inspect` authenticates the enrolled Phase 2 cluster and
executes read-only PostgreSQL 18 queries. JSON includes the server version/start time,
cluster identifier, insert/write/flush LSN, WAL segment/offset, `pg_stat_wal`,
`pg_stat_checkpointer`, `pg_control_checkpoint()`, `pg_control_recovery()` and a whitelist of
actual settings, their units/source and pending-restart flags. SQL inspection uses bootstrap
administration for control information; transfers still use the restricted application role.

PostgreSQL uses WAL records to redo changes during recovery. Log persistence precedes the
corresponding durable data-page changes. See the [PostgreSQL 18 WAL introduction](https://www.postgresql.org/docs/18/wal-intro.html).
This experiment checks observed recovery under the actual recorded settings; it cannot
prove that hardware honors flush requests in every failure mode.

`pg_current_wal_insert_lsn()` reports the logical insertion position;
`pg_current_wal_lsn()` reports the write position; `pg_current_wal_flush_lsn()` reports the
flush position. Samples are successive reads, not a single atomic WAL snapshot. A difference
between observations is cluster-wide byte movement, including background activity, rather
than exact transfer cost. See [WAL functions](https://www.postgresql.org/docs/18/functions-admin.html).

PostgreSQL 18 `pg_stat_wal` exposes `wal_records`, `wal_fpi`, `wal_bytes`,
`wal_buffers_full` and `stats_reset`. Checkpointer counters include requests, timed events,
completed checkpoints (`num_done`), write/sync times and written buffers. Requested/timed
counts need not equal completed checkpoints. Counters may lag and reset across a crash;
the result records both samples and reset timestamps instead of manufacturing a delta.
See [statistics](https://www.postgresql.org/docs/18/monitoring-stats.html).
Control-file checkpoint information includes checkpoint/redo LSNs and timeline;
see [control data functions](https://www.postgresql.org/docs/18/functions-info.html).

No explicit CHECKPOINT or statistics reset is necessary for these scenarios. The capture
observes initialization, normal shutdown, scheduled activity and recovery checkpoints.
`pg_waldump --version` is verified, but no live WAL records are dumped: PostgreSQL documents
that [pg_waldump can return incorrect results on a running server](https://www.postgresql.org/docs/18/pgwaldump.html).
No segment is renamed, copied for a backup workflow, deleted or manually altered.

## Durability and interpretation

The injector requires `fsync=on`, `synchronous_commit=on` and `full_page_writes=on` on the
application connection. `wal_level=replica` is the image default; no standby is configured.
Checkpoint/WAL configuration is recorded per run. PostgreSQL documents the persistence
and full-page-write implications in [WAL configuration](https://www.postgresql.org/docs/18/runtime-config-wal.html).
A container SIGKILL terminates server processes while the host kernel/storage remain alive.
It is not physical power loss, disk corruption, host reboot or lost filesystem cache.
See [WAL reliability](https://www.postgresql.org/docs/18/wal-reliability.html) for storage limits.

The application reports success only after COMMIT acknowledgement. SQLSTATE 40003/08007,
missing SQLSTATE and interruption during COMMIT retain uncertainty and the original UUID.
A missing row observed once does not prove rollback while another transaction may still
complete. Reuse the same UUID and identical payload to serialize and reconcile.

CR-03 deliberately terminates a real client after its driver received COMMIT acknowledgement
but before the caller received the result. The instrumented supervisor observes the driver
ACK and knows the commit was acknowledged; the caller lacks the delivered response.
Reconciliation finds exactly one committed record.
This is evidence of caller-response loss, **not** a reproduced server-to-driver lost ACK.
Driver-level uncertain-COMMIT regressions remain explicitly simulated unit tests.

## Isolated installation and reproduction

Run from the repository root, using the existing pinned CPython 3.14 environment.
No new dependencies are needed. The setup validator requires the two protected installations'
private configurations to compare credentials; this is an additional isolated installation,
not a promise of a standalone clean-host Python setup.

```bash
.venv/bin/python scripts/bootstrap_phase2.py
.venv/bin/python -m dbresilience.experiments inspect
.venv/bin/python -m dbresilience.experiments WAL-01
.venv/bin/python -m dbresilience.experiments CR-01
.venv/bin/python -m dbresilience.experiments CR-03
.venv/bin/python -m dbresilience.experiments dry-run
```

Bootstrap refuses existing matching containers, volumes, networks or credentials. It checks
port 55434, at least 1 GiB available memory and 2 GiB free Docker-storage capacity, and the
already available pinned amd64 image. It generates independent mode-0600 credentials,
uses `compose.phase2.yaml`, creates a fresh volume and enrolls immutable container/cluster
identity under `.local/phase2/identity.json`. An interrupted bootstrap retains resources for
review; it never deletes them or silently adopts an existing database. Do not rerun bootstrap
as a recovery command. The Phase 1 schema/bootstrap are reused on the new empty cluster,
then only its metadata constraint/phase are set to 2.

| Resource | Exact identity |
| --- | --- |
| Compose project | `dbresilience_phase2_crash` |
| Service/container | `postgres` / `dbresilience_phase2_crash-postgres-1` |
| Volume | `dbresilience_phase2_crash_pgdata` |
| Network | `dbresilience_phase2_crash_lab` |
| Endpoint | `127.0.0.1:55434` → container TCP 5432 |
| PGDATA / mount | `/var/lib/postgresql/18/docker` / `/var/lib/postgresql` |
| Labels | `org.dbresilience.scope=phase2`, `org.dbresilience.experiment=wal-crash` |
| Image | `postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc` |

The host-side inspector rejects extra containers, unknown labels, ports, mounts, networks,
privileged/host-PID modes, automatic restart, changed image/container/cluster/volume identity,
unhealthy or ambiguous state. Its identity receipt is local operator-controlled evidence,
not a cryptographic defense against a hostile Docker administrator.

## Separately authorized crash execution

Read the dry-run first. Obtain explicit authorization for the exact container/cluster and
number of cycles. Identifiers below are placeholders to copy from the enrolled target,
not discovery rules that silently accept a replacement resource.

```bash
.venv/bin/python -m dbresilience.experiments CR-02 --allow-sigkill \
  --container-id '<ENROLLED_CONTAINER_ID>' --cluster-id '<ENROLLED_CLUSTER_ID>'
.venv/bin/python -m dbresilience.experiments CR-LOAD --allow-sigkill \
  --container-id '<ENROLLED_CONTAINER_ID>' --cluster-id '<ENROLLED_CLUSTER_ID>'
```

Each command records the exact `docker kill --signal SIGKILL <ID>` invocation after a final
live verification and pre-crash integrity check. Recovery validates the same stopped resource,
uses `docker start <ID>`, waits up to 90 seconds for health plus authenticated cluster identity,
then captures logs and compares complete account/transfer/ledger snapshots. No name-based
fallback, resource recreation or volume cleanup is performed. If an attempt fails, inspect
its retained run before further action; do not automatically repeat a crash.

For an ordinary stop outside experiments, first verify the target with `dry-run`, then use
the explicit project/file/environment with `stop --timeout -1 postgres`. Starting the same
container retains its volume. Never use volume-removal flags. Both protected Phase 1 labs
must remain excluded from all Phase 2 lifecycle operations.


## Corrective execution contract

The [corrective report](phase2-corrective-report.md) describes changes after the historical
experiments. Imported `run_scenario()` validates an explicit scenario allowlist before
resource access or evidence creation. Both destructive scenarios require boolean `execute=True`
and exact container/cluster identities. The injector revalidates the enrolled target immediately
before acting. CLI validation is additional protection, not the authorization boundary.

Bootstrap compares the entire resolved Compose model with an allowlisted configuration.
Unknown fields and extra ports/mounts/resources are rejected. Known inert renderer defaults
are narrowly normalized. Expected authentication settings and generated credentials are
compared in memory. Startup consumes that validated JSON on stdin via `--file -`, avoiding
a second read of a mutable Compose file. A different renderer representation fails closed;
no new real renderer/startup validation was authorized during correction.

Each scenario has a monotonic 180-second operation budget. Recovery, including offline
identity/start/readiness/log capture, uses at most the remaining budget and its own 90-second
cap. Nested deadlines never extend the parent. Docker, nonblocking psycopg connection/query
waits, framed IPC and subprocess waits receive remaining time. Checks reject late success.
The psycopg adapter is used only for explicit Phase 2 deadline scopes; Phase 1 connector
parameters and transfer behavior are unchanged. Native query timeout remains a driver error
so an interrupted COMMIT preserves its original uncertain-outcome contract.

Owned clients use `subprocess.Popen` and bounded JSON socket frames instead of an interpreter
shutdown join. Identity checks bind management to the creating parent, original process
object/PID, launch command and internal launch token. Cleanup has a separate five-second
budget: cooperative abort, then termination and finally kill only of that owned client if
necessary. Repeated failed cleanup does not silently wait again. No child signals were
actually sent during corrective unit tests. PostgreSQL SIGKILL remains separately gated.
Kernel scheduling, filesystem stalls and process creation are not hard real-time guarantees;
application waits have explicit budgets and timeout/inconclusive handling.

### Commit observations, schema version 2

New records separate `client_observed_outcome`, `supervisor_observed_state`, `commit_sent`,
`driver_ack_received` and `postgres_effect_after_reconciliation`. `commit_sent=null` means
wire delivery was not observed; it does not mean false. Load scenarios additionally record
`commit_sent_before_fault=false` and the confirmed database effect before retry.

CR-01's graceful client can initially classify its interrupted driver call as `unknown`.
The supervisor separately proves that no COMMIT was sent and that the backend exited with
an unchanged snapshot. CR-03 explicitly records an observed driver ACK before client exit;
the supervisor knows the commit was acknowledged. It is caller-result delivery loss, not
PostgreSQL-to-driver lost ACK. Reconciliation retains the original UUID and payload.
Historical schema-version-1 observations remain unchanged and retain their original labels.

### Evidence publication and incomplete runs

The publisher checks required artifacts, parseable JSON and matching event history before
finalization. Files use exclusively created temporary files and atomic no-replace links.
Summary and hashes are prepared and verified before `result.json` is published as the final
completion marker. Existing artifacts/completed runs are never overwritten. Finalization
is single-attempt; execution errors retain their original exception even if evidence output
also fails. Execution failure and publication failure are separate fields in a best-effort
`incomplete.json` marker with status `inconclusive`.

For an incomplete run, preserve its entire directory, initial context, events, partial files
and temporary files. A missing final result is not success. Do not finalize or retry a fault
in place. Review the recorded UUIDs and reconcile against the same verified target only under
appropriate authorization. If a final result already exists after a temporary-file cleanup
error, preserve it and verify every manifest entry before interpreting it; do not overwrite
it with a fabricated failed experiment. Perform a new authorized attempt under a new run ID.
No incomplete-run cleanup or new experiment was performed by the corrective session.

## Current validation boundary

The [closure report](phase2-closure.md) separates subsequent real Gate B client/WAL evidence
and one approved native SQL/IPC/helper runtime validation from historical server-crash runs.
The current Compose renderer passed its strict pre-start model without resource creation.
The existing cluster was started after reboot only after new approval; this was not another
crash/recovery experiment. Revised CR-02/CR-LOAD execution and corrected fresh bootstrap
remain unexecuted. Do not rerun bootstrap or the destructive commands above to recover an
existing stopped cluster; use the [post-reboot procedure](runtime-validation.md#recovery-after-a-host-reboot).

The [pre-PR remediation](phase2-audit-remediation.md) adds direct injector boolean validation
and safe static/unit checks only. Historical CR-LOAD verifies two concurrent open transactions
held before COMMIT and earlier acknowledged commits. Sustained transaction arrival and COMMIT
activity during failure remain NOT VERIFIED, as do current corrected crash recovery and a
fresh corrected bootstrap. The [future test proposal](phase2-sustained-load-proposal.md) has
not been implemented or executed.
