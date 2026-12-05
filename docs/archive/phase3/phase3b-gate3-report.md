# Phase 3B Gate 3 controlled bootstrap attempt

Verdict: **BLOCKED**. Gate 3 is **not complete**. PostgreSQL was not started or initialized.
Date: 2026-10-28 UTC (2026-10-27 local). The attempted execution stopped at the post-create
mount guard, before the start request. No automatic retry, repair, deletion or recreation ran.
The earlier [preparation report](phase3b-gate3-preparation.md) and its evidence remain unchanged.

## Baseline and authorization

The first Git inspection found Fase_3 at b7e14bf1aa451d73be79fe2f63c910d965121110.
The recorded preflight and final HEAD/origin/Fase_3 are
c9d2e05f7ddfbce38f50a72ac7ac3f4eebb42ec4 (additional commit Puerta B, parent b7e14bf).
Read-only comparison confirms that commit contains all 25 reviewed preparation source hashes;
forensic recomputation confirms the consumed plan was bound to c9d2e05, not a stale HEAD.
The agent executed no commit or push command and did not revert or overwrite that advance.
Merged baseline remains 4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f. No branch switch,
main modification, staging or history rewrite was performed by this execution.

The operator explicitly authorized this Gate 3 bootstrap and orderly shutdown of the owned
new primary only. Gate 4, pgBackRest/WAL operations, backup/restore, destructive tests and
Phase 4/5 remained excluded. The controller required its fresh interactive one-use challenge
bound to the current plan/source/native identities; the grant was consumed once.
Plan SHA-256: af736fc6eeff4523fefeba5f218336789468de735ba6330e33a736577911c99b.
Neither historical approval nor an operator JSON file supplied execution authority.

## Actual preflight

Docker was already active; no daemon start/restart/configuration change occurred. Root-peer
native discovery revalidated the same daemon/default context and reviewed built-in bridge
recreation. All protected resources and Gate 2 enrollment matched. The image remained
sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a;
no pull, build or binary probe container ran. Its PostgreSQL 18.6/pgBackRest 2.60.0 software
identity derives from the retained Gate 1 evidence and identical image content ID.

All four enrolled volumes had native UsageData Size=0 and RefCount=0. No Phase 3 primary,
bootstrap permit or incomplete-job hold existed, and ports 55435/55436 were free. Private
credential modes/hash/HMAC bindings were revalidated without exposing values. Native
zero-byte/unused volumes exclude an initialized cluster; full directory emptiness/inodes
and ownership were still delegated to the guarded worker before its first write.

Conservative admission passed with **18461917184 available bytes** and **2800316416 bytes
available RAM**. The 15 GiB admission, 3 GiB hard stop and all existing WAL/storage thresholds
were retained. No smaller budget, cleanup or capacity reservation was selected.

An initial sandbox systemd read was denied. The first escalated read-only preflight did not
start because automatic approval review timed out; its permitted single read-only retry
succeeded. This was not a Docker operation retry or a bootstrap retry.

## Controller changes qualified before execution

The previous controller had no shutdown capability. A separately armed in-memory cleanup
grant now binds only the returned new container ID, exact configuration and enrolled volume
identities. The reviewed plan reserves it before start. Cleanup can operate on HOLD, once,
within its deadline; foreign identities, changed mounts or expired/reused grants are refused.

The exact permitted stop route is POST /containers/OWNED_ID/stop?signal=SIGINT&t=-1. Docker's
negative timeout disables forced SIGKILL escalation; the client still has a 30-second deadline.
Client timeout means UNKNOWN, never proof of cancellation or permission to retry. This agrees
with the [official stop documentation](https://docs.docker.com/reference/cli/docker/container/stop/)
and [official client implementation](https://github.com/moby/moby/blob/master/client/container_stop.go).
This shutdown implementation was tested with mocks, **not exercised on PostgreSQL** here.

Added bounded Docker log-frame decoding/redaction, CPU/memory/process observations, repeated
mount/configuration checks, and read-only initial database owner/table/role-privilege checks.
Bootstrap SQL also denies PUBLIC connections to postgres/template1 in the new cluster;
it was not executed. Only the approved synthetic database, restricted roles and enrollment
are planned; financial tables/workload remain a later separately authorized step.

The default Compose lock, original planner execution refusal and source-bound authorization
remain active. No generic exec, shell command, kill, restart, delete, pull or build API was
added. A host/Docker administrator remains outside this application trust boundary.

## Observed result and exact blocker

The controller created exactly one container, HTTP 201:

`dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8`

Name: dbresilience_phase3_pitr-primary-1. No other Docker resource was created. The subsequent
inspection raised **bootstrap_mount_configuration_changed**. In HostConfig.Mounts, Docker
omitted ReadOnly for all three planned writable volumes:

| Destination | Planned field | Observed field | Effective Mounts.RW |
| --- | --- | --- | --- |
| /var/lib/postgresql | ReadOnly=false | absent | true |
| /var/lib/pgbackrest | ReadOnly=false | absent | true |
| /var/lib/pgbackrest/archive | ReadOnly=false | absent | true |

Mounts.RW is inspection metadata for the configured mount; it is not evidence of a live
kernel mount or actual filesystem ownership/permissions in a container that never started.

The guard compares get(ReadOnly) to the explicit False value, so absent/null fails. This is
a native API serialization/default assumption in the controller, not evidence of a foreign
volume or read-only effective mount. No normalization exception was introduced after the
failure and no start was attempted. A synthetic regression reproduces the observed HOLD;
it documents current refusal, not a completed interoperability fix.

Final native state is **created**, Running=false, PID=0, RestartCount=0, with StartedAt and
FinishedAt at their zero timestamps. ExitCode=0 is only the default created-state field;
it is **not** a PostgreSQL successful-exit or clean-shutdown result. There are no bootstrap
server logs because no process ran. No SQL session, initdb, role/database creation, PGDATA
permission setup, WAL generation or archive command execution occurred.

The cleanup grant was not armed because the mount guard failed first. No shutdown signal
was necessary or sent to a container that had never started. The controller exited **2** and
retained a durable abort hold, the exclusive private permit and the created container.
The expired/used permit and historical approval do not authorize a later start.

## Preservation and capacity after refusal

Read-only inspection confirms all four Gate 2 volumes still report **0 bytes**. Their exact
metadata match the authenticated receipt; recovery was never mounted. The Phase 3 network
has no active endpoint. Both reserved ports remain free. The three historical PostgreSQL
containers remain exited/restart count zero with identical inspected metadata. Original
PostgreSQL/Oracle volumes, all network identities and unrelated images match the preflight.
No financial contents were queried. Metadata/size checks do not attest byte-for-byte data.

Post-refusal filesystem availability: **18438512640 bytes**, above 15 GiB. The 23404544-byte
interval difference includes evidence, Docker metadata and other host activity; it is not a
measured PostgreSQL footprint or a precise attribution to container creation. Storage remains
shared with Docker/containerd/workspace, without host-loss isolation or off-host backup.
The separate final preservation sample observed 18428223488 available bytes and the same
never-started state, zero-byte volumes, free ports and protected metadata. Final inventory
is 4 containers, 8 volumes, 8 networks and 5 images; only the approved created container was added.

## Safe tests, evidence and acceptance

Before execution, the reviewed complete suite passed **1127 tests in 4.70s**, zero failed/skipped.
After the refusal, the complete suite passed **1128 in 4.88s**, zero failed/skipped. Seventeen
cases were added to the previous 1111 baseline: CPU/memory/process validation, owned shutdown,
unknown completion/replay, log framing, and the native omitted-false reproducer. These are
safe mocks/temporary fixtures, not live bootstrap or shutdown verification. Ruff lint/format
passed (71 files). Initial import-order/line-length lint diagnostics were fixed and retained.
Python AST passed for 71 files, Bash syntax for 8, public JSON/JSONL for 213. Relevant local
Markdown references, dependency consistency, secret/path scans, historical manifests and
git diff --check passed. SQL/mount/kernel/process observations unavailable without startup
remain explicitly NOT VERIFIED rather than inferred from these checks.

Full private native snapshots, source hashes, controller output, approval/creation records,
failure/hold, mount diagnostics, unit/static outputs and exit codes remain under
.local/phase3b-gate3-execution/ and .local/phase3b-final/. Credentials/permit remain in
.local/phase3/, excluded from Git. Public derivatives contain no passwords, private source
paths, approval challenges or signing material. See the [sanitized evidence index](../../evidence/phase3b-gate3/README.md).

| Criterion | Result | Basis |
| --- | --- | --- |
| Git, image, daemon, bridge reconciliation, receipt and capacity | PASS | Actual preflight |
| Exclusive primary container creation | PASS | HTTP 201 and native ID |
| Post-create mount contract | FAIL | Omitted ReadOnly=false fields rejected |
| Safe refusal before start and no automatic retry | PASS | Controller exit 2 and native created state |
| Mounted permissions/emptiness worker | NOT RUN | Entrypoint never executed |
| PostgreSQL initialization/start | NOT RUN | Running=false, PID=0, no StartedAt |
| Live version/system identifier/SQL roles/marker/settings/integrity | NOT VERIFIED | No SQL session |
| Live 300-second runtime monitoring | NOT RUN | No running primary |
| Orderly PostgreSQL shutdown | NOT RUN | No process to stop; implementation is mock-tested only |
| Historical resource preservation | PASS | Native metadata comparison |
| Safe unit/static checks | PASS | Newly executed, separate from historical tests |
| Gate 4, backup/restore/PITR and RPO/RTO | NOT RUN | Outside authorization; no measurements |
| Complete Gate 3 acceptance | FAIL | Required bootstrap/SQL/shutdown not reached |

## Required independent review

Review Docker's omitted-false mount representation and effective RW verification, retaining
strict types, NoCopy, exact source/destination, labels, identities and symlink protections.
Any correction requires focused regression tests before another operational grant. A new
plan must explicitly address the retained never-started container and existing permit/HOLD;
the fresh-create controller intentionally refuses them. No blanket guard relaxation, hold
removal, container replacement, resource deletion or reuse of the consumed authorization is
performed by this report. Stop for external review; do not proceed to Gate 4 or BK-01.
