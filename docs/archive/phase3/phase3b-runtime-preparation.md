# Phase 3 runtime infrastructure preparation

Status: **PASS WITH LIMITATIONS FOR INDEPENDENT REVIEW; BLOCKED FOR RUNTIME**.
Validation: 2026-10-27 UTC. Starting branch Fase_3, HEAD and origin/Fase_3
`f8f4598c5a4090ea74497b2271a33c8b57aca2ea`; approved merged baseline and origin/main
`4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`. Initial worktree/index were clean; no interrupted
Git operation or unexpected commit was observed. Local main is untouched. Historical reports
and evidence retain their original qualification.

This package prepares read-only observations, process supervision and capacity assessment.
It does not unlock the planner/entrypoint or provision a database. BK-01, PITR-01, PITR-02,
bootstrap, archiving, backups, restores and actual RPO/RTO remain **NOT VERIFIED**.
[Evidence and exact commands](../../evidence/phase3b-preparation/README.md) separate current checks
from historical results. No dependency, existing credential or host configuration is changed.

## Implemented components

| Component | Responsibility |
| --- | --- |
| `backup_runtime.py` | Fresh Docker inspection against private enrollment; future read-only primary identity connection |
| `backup_process.py` | Exact read-only argv, monotonic budgets, owned direct-child cleanup and explicit unknown completion |
| `backup_capacity.py` | Real filesystem metrics, explicit admission scenario, separate storage signals and growth alarms |
| `check_phase3_configuration.py` | Static review of Compose-rendered JSON and actual source configurations; never execution authorization |

Phase 1/2 source, SQL, financial behavior, existing Phase 3 planners/guards, Compose, Dockerfile,
authentication configuration and both execution locks are unchanged.

## Discovery and enrollment

The adapter uses the fixed local Docker Unix socket, an absolute Docker executable and a
scrubbed environment. It addresses enrolled full container/network IDs, content-addressed image
IDs and only the four reserved volume names. There is no remote context/name fallback, `exec`,
start/create/build/delete operation or JSON authorization loader. Fresh metadata comes from
[Docker inspect](https://docs.docker.com/reference/cli/docker/inspect/). Config.Env and password
contents are never captured; stdout is data excluded from result repr, while stderr and raw
exception text are discarded. Full observations still belong in private evidence.

Enrollment binds project/stanza, fresh system identifier, repository UUID, daemon ID, container
ID, image ID, optional real registry RepoDigest, network ID, service and three volume receipts.
Guards check exact critical labels, name/role, entrypoint/command/user, namespaces, privilege,
restart policy, capabilities/devices, loopback ports, network membership and **all** mounts.
Only `127.0.0.1:55435` is accepted for primary and configured `127.0.0.1:55436` for stopped
recovery. Nested repository/archive volume sources and read/write access must match; recovery
cannot mount primary_data. The sole host bind is the exact read-only private password file;
only its type, path, ownership, mode and link-count metadata is inspected.

Docker volumes have **no native immutable ID**. Receipts bind name, local driver, empty options,
exact CreatedAt, mountpoint, labels and the container's Source/Name binding. They cannot defeat
a hostile Docker administrator or authenticate repository file contents. Repository/archive
volumes additionally require project label `org.dbresilience.repository-id` matching enrollment.
This is not an invented pgBackRest metadata field. Current locked Compose has no generated UUID
label: future reviewed provisioning must add it. No real enrollment receipt is created here.
Active peer IDs are explicit; stopped recovery endpoints are absent from Docker network inspect.

Two fresh snapshots must agree within an inherited 30-second budget. Missing/malformed data,
bad status, wrong identity or a changing snapshot fails closed. The result always says
`authorized=false`. Successive inspections are **not atomic** and do not eliminate TOCTOU.
Future workers must pin mounts/inodes and repeat guards immediately before operations. There
is no guarantee against hostile same-user/root/Docker administrators.

### Future PostgreSQL identity

`discover_postgres()` has no CLI and is never called against a live database in these checks.
It brackets one read-only query with fresh Docker inspection, using the existing bounded
psycopg connection. It selects only host/hostaddr 127.0.0.1, port 55435, phase3_synthetic and
phase3_observer with an explicit credential, passfile=/dev/null and no inherited PG environment.
The session uses read-only defaults, five-second statement timeout and pg_catalog search path;
the entire observation shares 30 seconds and has no retry.

Require exactly server_version_num 180006, server port 5432, primary data_directory, database,
user, non-recovery primary role, system identifier and one marker matching project/stanza/repo
UUID. Missing/duplicate marker rows, protected/wrong cluster or version fail closed. The query
uses documented [control/session functions](https://www.postgresql.org/docs/18/functions-info.html)
and never financial tables. It deliberately accepts only the primary service; recovered-server
identity/readiness is still a future worker responsibility.

Future bootstrap must create `dbresilience_phase3.enrollment` with one immutable row and a
distinct SCRAM phase3_observer credential. Revoke public writes; grant only needed SELECT and
pg_control_system() access. Access to data_directory is restricted and requires reviewed
settings privilege or a narrowly scoped function. No broad financial privilege is needed.
The observer must not reuse the admin credential. No role, relation, grant, secret or marker
is actually created or enrolled here; this query is an explicit future bootstrap contract.

## Process supervision

Only pgbackrest version, postgres --version, a fixed Docker daemon-ID query and exact field
projection inspect commands are accepted. argv is materialized once with bounded word count.
Extra words, changed templates, abbreviated IDs, shell strings, mappings or mutating commands
are rejected before spawn. Existing backup plans describe future mutating argv; this package
has **no mutating launcher or in-container job supervisor**.

Children have shell=False, fixed environment, no stdin and discarded stderr. A selector bounds
stdout at 1 MiB without an unbounded post-kill drain. Monotonic time includes spawn, reading and
exit wait, and inherits any shorter parent budget. Probes default to ten seconds (maximum 120)
inside the aggregate discovery budget. Uncertain completion gets a separate two-second cleanup
budget. Only the original returned Popen child can be killed/reaped; no operator-supplied PID,
process group, Docker daemon or container receives a signal. Streams close on all paths.
These budgets assume responsive kernel process, signal and filesystem operations: Python cannot
preempt an uninterruptible syscall.

| Result | Meaning |
| --- | --- |
| success | Zero exit and output observed within deadline; direct child cleanup confirmed |
| failed | Positive nonzero direct-child exit confirmed |
| not_started | Pre-spawn rejection/deadline or launch failure |
| unknown | Timeout, signal, read/wait/output-limit/cleanup failure; completion is unverified |

`cleanup_confirmed` applies only to the owned direct child. Killing Docker CLI does not cancel
or classify a remote job. Future job control must independently track worker ownership, budget,
locks, cancellation and final status. Unknown completion requires an operator hold, retained
artifacts and reviewed reconciliation. No automatic retry, rollback claim, target deletion,
expiration, container signal or cleanup policy is implemented.

## Capacity policy

At 02:04:54 UTC, df observed **13440962560 available bytes (about 12.52 GiB)**. Workspace,
`/var/lib/docker` and `/var/lib/containerd` share `/dev/nvme0n1p5`, device 66309,
116426747904 total bytes. Docker root is `/var/lib/docker`, driver overlayfs, Engine 29.9.2.
Available RAM was 2762256384 bytes out of 8007004160; available swap 3114053632 bytes.
These are transient observations, not reservations or future admission guarantees.

Conservative admission remains **16106127360 bytes (15 GiB)** and fails. The
[minimal proposal](phase3a-remediation.md#minimal-bounded-experiment-proposal) remains
**10737418240 bytes (10 GiB)** including **3221225472 bytes (3 GiB)** reserve, seven GiB estimated
work. Its 16-MiB logical/256-MiB physical dataset, 10000-transfer, 20-minute and one-backup
limits remain unmeasured experiment constraints. Selecting minimal requires explicit review;
default conservative failure never falls back. Even eligible admission returns authorized=false.
Other host consumers can consume that apparent margin. **Runtime remains BLOCKED.**

| Signal | Warn, inclusive bytes | Block new work, inclusive bytes |
| --- | ---: | ---: |
| Filesystem available | <=4294967296 (4 GiB) | <=3221225472 (3 GiB) |
| Local pg_wal | >=805306368 (768 MiB) | >=1073741824 (1 GiB) |
| Archived WAL, raw equivalent | >=402653184 (384 MiB) | >=469762048 (448 MiB) |
| Generated WAL since enrollment | >=402653184 (384 MiB) | >=469762048 (448 MiB) |
| Backup repository excluding nested archive | >=469762048 (448 MiB) | >=536870912 (512 MiB) |
| Recovery volume including replay WAL | >=1342177280 (1280 MiB) | >=1610612736 (1536 MiB) |

Repository metadata is included within its deliberately stricter 512-MiB stop budget. No
compression saving is assumed. Counters must be actual nonnegative integer bytes, not bool,
fractional or missing values. Samples must be <=1 second old; consecutive samples <=1 second
apart, on the same device, without archive/generated counter resets. A one-second growth
projection also blocks impending filesystem/WAL exhaustion before absolute thresholds.

The filesystem collector uses existing-path metadata/statvfs without walking Docker storage.
WAL/archive/repository/recovery samples are injected in tests. Real size/LSN/archive-error
collectors, periodic scheduling, per-device allocation accounting and an abort controller
remain required. Do not replace raw-equivalent archive or generated WAL with compressed size,
double-count nested storage, substitute zero for missing data or continue after a monitor gap.
The caller must latch an abort hold until reviewed, even if later samples look healthy.
Duration and max_wal_size are **not hard WAL bounds**; samples cannot prevent arbitrary bursts.
No automatic deletion, expiration, shutdown, reservation or WAL removal exists.
Separate volumes share one host/disk failure domain and offer no complete-host-loss protection.

## Image and configuration readiness

Static checks pass for the PostgreSQL 18.6 base digest, PGDG pgBackRest 2.60.0-1.pgdg12+1 pin,
PGDATA/stanza, nested mounts, SCRAM/peer map, loopback ports, healthchecks, access modes and both
startup locks. Rendered JSON contains only a secret file path. The static script outputs
authorized=false and cannot execute JSON. It is a focused source preflight, not a complete
Compose security policy, SQL parser or proof of native image conformance.

The [pinned upstream Dockerfile](https://github.com/docker-library/postgres/blob/e00e1bd34ec5c8a8e7ad89b273b3d42efaf6d5bc/18/bookworm/Dockerfile)
defines UID/GID 999:999 and PostgreSQL 18 volume layout. Its
[entrypoint](https://github.com/docker-library/postgres/blob/e00e1bd34ec5c8a8e7ad89b273b3d42efaf6d5bc/18/bookworm/docker-entrypoint.sh)
prepares PGDATA/socket ownership, drops root and initializes empty PGDATA using POSTGRES_*
settings; it does not prepare repository/archive ownership. Local base-image inspection confirms
ID/RepoDigest, official entrypoint, root-default user and `/var/lib/postgresql` volume. It does
not prove that a derivative preserves UID/GID, installs pgBackRest or initializes correctly.
The [2.60.0 release](https://pgbackrest.org/release.html) and previous compatibility decision
remain applicable. No package was downloaded/installed; derivative image/digest remain absent.
Native command compatibility using the [command reference](https://pgbackrest.org/command.html)
and actual backup/restore remains NOT VERIFIED.

Discovery expects the **future reviewed official entrypoint** for a running primary/prepared
recovery container. Current Compose retains its exit-78 entrypoint and cannot bootstrap PG.
Do not remove it merely to make discovery pass. Future image verification must inspect the
actual content ID/platform, package versions/dependencies, UID/GID, entrypoint, PGDATA, tools
and configuration using separately authorized offline probes. Record a registry digest only
if one actually exists; a local image ID is not a registry manifest digest. Signed PGDG
metadata/maintainer scripts and transitive package reproducibility still need review.

Worker permission preparation must establish 999:999 access on both nested repository mounts,
0700/0750 recovery PGDATA, socket peer access and writable /tmp lock/log paths. It must not
chmod/chown host Docker directories. Those permissions and bootstrap SCRAM behavior are
NOT VERIFIED. pg_isready alone is insufficient authenticated readiness.

## Actual verification and preservation

The final safe suite passed **923 tests in 2.85s, zero failed and zero skipped**: 689 baseline
plus 234 new cases. Negative cases cover identity/role/version/label/repository mismatches,
replacement receipts, unknown/missing/duplicate mounts, isolated recovery, malformed schemas,
snapshot changes, connection overrides, exact argv/deadlines, output bounds, failed cleanup,
uncertain completion, missing/stale signals, disk-full/rapid growth and static mutations.
Tests use synthetic JSON, fake Popen handles and temporary credential metadata. Temporary
statvfs and read-only host/Docker observations are real; mocks are never recovery proof.

Ruff lint passes; Python formatting passes for 62 files. Broad formatting including Markdown
finds three unchanged historical captures with embedded Python; their bytes are preserved
and exit 1 retained. Syntax/JSON/reference/privacy/preservation/diff results are in the evidence
index. Intermediate outputs/failures remain private, separate from final qualification.

Docker was already active; no start/restart/reconfiguration occurred. The three protected
labs were exited, exit code 0/PID 0, and their projected before/after metadata is compared
without financial queries. No Phase 3 resources exist. Ports 55435/55436 had no listener in
the successful sample; they are not reserved. Docker/port reads needed sandbox permission.
Initial denied socket/netlink reads and a failed mountpoint-format stat are recorded; narrower
device IDs and approved port reads succeeded. They are not represented as successful checks.

## Required future authorization gates

| Operation | Preconditions, side effects, evidence and failure policy |
| --- | --- |
| Build image | External review, explicit build permission, capacity decision, signed PGDG/package/maintainer-script inspection. Creates image/build artifacts only; retain exact packages/build output/content ID. Failed build blocks bootstrap; no automatic cleanup. |
| Verify image | Explicit permission for any offline disposable tool-probe container. No PG initialization. Record actual users, versions/configs, content identity and real digest if available; mismatch blocks use. |
| Generate private enrollment | Explicit independent admin/observer secret and marker provisioning approval; private regular 0600 files, no Phase 1/2 reuse or secret-bearing logs. Failure retains evidence privately. |
| Create new resources | Fresh capacity/port/absence checks and exact project, IDs, labels/UUIDs; explicit network/volume/container and scoped permission-preparation authorization. Never replace existing identities. |
| Bootstrap primary | Separately reviewed lock change and bootstrap worker; explicit startup of only the new primary. Verify SCRAM/peer, image, paths, permissions, observer grants and cluster marker. Failure retains artifacts, no automatic restart/removal. |
| Stanza and WAL checks | Reviewed in-container ownership/deadline/cancellation and real storage/error collectors with abort hold. Explicit stanza-create/check/WAL-switch/archive permission for the enrolled lab only; retain native output/errors. |
| First full backup | All preceding gates, monitored bounded tiny synthetic workload, verified capacity and explicit backup authorization. Retain native metadata/verification/WAL proof. Unknown completion prohibits retry/expiration. Backup alone does not satisfy BK-01 restore acceptance. |
| Recovery experiments | Worker inode/mount checks, independent empty destination, timeline/history/WAL validation, explicit target and restore/startup/financial validation authorization. No actual result exists yet. |

Each future operation requires UTC/monotonic events, exact IDs/source hashes, observed effects,
result classification and cleanup disposition. Retain incomplete data, backups, WAL, locks and
logs on failure/uncertainty. Cleanup, reuse, retry or graceful stop requires separate reviewed
resource-specific approval. No protected lab may be altered as an abort action.
Provisioning, remote-job control, worker inode guards, real WAL/space collection and recovered
financial validation remain implementation gaps; passing units does not waive them.

**NOT RUN:** image pull/build, Docker resource creation, PG lifecycle/connection, SQL, real
pgBackRest/stanza/check/archive/backup/restore, WAL deletion, crash tests, credential changes,
Phase 4/5, Git stage/commit/push/branch switch/merge/PR. Stop for independent technical review.
This does not complete Phase 3.
