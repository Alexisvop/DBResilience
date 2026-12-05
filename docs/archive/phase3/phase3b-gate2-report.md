# Phase 3B Gate 2 — Isolated resource provisioning

Date: 2026-10-27 UTC. Verdict: **PASS WITH DOCUMENTED LIMITATIONS, Gate 2 only**.
Four independent local volumes and one bridge were provisioned once after explicit
resource-specific approval. Private credentials and a signed enrollment receipt were created
and verified. **No container was created or started. PostgreSQL, pgBackRest operations,
BK-01 and PITR remain NOT RUN.** This is not Phase 3B acceptance.

The [evidence index](../../evidence/phase3b-gate2/README.md) distinguishes actual native observations
from the safe unit tests. The earlier [provisioning preparation](phase3b-provisioning.md),
[Gate 1](phase3b-gate1-report.md), Phase 3A reports and their evidence remain unchanged.

## Baseline and admission

Branch Fase_3; HEAD and origin/Fase_3:
`b7e14bf1aa451d73be79fe2f63c910d965121110`. Approved origin/main baseline:
`4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`. Local main remains the previously stale
`a390c8da9a31dd3f1871b637493d6f59d1545195`. No branch switch, reset, staging or publication.
Pending changes matched the previously reviewed preparation snapshot. The index was empty.

Arch Linux x86_64, kernel 7.2.11-arch1-1, CPython 3.14.8, Docker Engine 29.9.2,
Compose 5.6.1, default context, fixed local Unix socket with root peer validation.
Docker was already active and was not restarted/reconfigured. Its enrolled daemon identity
and the complete projected protected baseline matched the preceding preparation.
Docker root is `/var/lib/docker`, overlayfs/containerd snapshotter. Workspace, Docker and
containerd share one ext4 filesystem; no independent storage-device failure boundary exists.

The immutable Gate 1 image remained
`sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a`.
Its PostgreSQL 18.6/pgBackRest 2.60.0 versions were established by Gate 1. This gate did not
rebuild/pull it or rerun any container probe. Host ports 55435/55436 had no listener.

Before creating credentials or resources, native discovery confirmed all reserved names
absent and the protected labs stopped. Conservative statvfs/f_bavail admission passed at
**19134709760 bytes**. No 10 GiB alternative, quota or reservation was selected.

## IPAM correction and pre-creation tests

The resource plan now pins `172.30.3.0/24`, gateway `172.30.3.1`, default IPAM driver.
Before every creation it checks observed Docker IPAM allocations and host IPv4 routes/
interface prefixes. Native existing Docker ranges were 172.17.0.0/16 through 172.21.0.0/16;
no observed overlap existed. Host collection uses two exact read-only `ip -j -4` commands,
with bounded output/deadlines, no shell or network connection. Unit infrastructure guards
also deny accidental live `ip` commands. Missing/failed/unknown observations fail closed.

Default routes are not exclusive allocations and are excluded from overlap matching. This
does not prove absence of unadvertised remote/VPN address space or future route changes.
There is no automatic alternate subnet. The plan and transport both reject changed IPAM.
The [Docker network reference](https://docs.docker.com/reference/cli/docker/network/create/)
documents explicit subnet/gateway configuration and overlap rejection. The bridge creates
the associated Docker routing/firewall/IPAM state; it is not an egress firewall.

The complete pre-creation safe suite passed **1023 tests in 3.23s**, zero failed/skipped.
This adds 14 IPAM/host-observation cases to the previous 1009-test preparation suite.
Ruff and Python format passed before any mutation. No real negative experiment ran.

## Observed execution and identities

One `scripts/phase3_provision.py --execute` invocation ran, with a fresh interactive grant
bound to the exact source, daemon and action bodies after human Gate 2 approval. No JSON
file/environment value alone supplied authorization. Five native POST operations completed;
the transport requires HTTP 201 and independent metadata verification. No operation retried.

| Resource | Name | Observed identity/access |
| --- | --- | --- |
| Primary volume | `dbresilience_phase3_pitr_primary_data` | local driver, local scope, primary role |
| Repository volume | `dbresilience_phase3_pitr_repository` | local driver, local scope, repository role |
| Archive volume | `dbresilience_phase3_pitr_wal_archive` | local driver, local scope, archive role |
| Recovery volume | `dbresilience_phase3_pitr_recovery_data` | local driver, local scope, recovery role |
| Bridge | `dbresilience_phase3_pitr_lab` | bridge driver, local scope, no endpoints |

All volumes were created at 2026-10-27T07:27:48Z, with project/logical-volume labels, exact
scope/experiment/role labels, one common repository UUID, a new creation nonce and a distinct
volume enrollment UUID. Full receipts, UUIDs, native CreatedAt/mountpoints and labels remain
private. These enrollment UUIDs are **not immutable IDs supplied by Docker**. No existing
container mounts a new volume. Docker reports zero links and 0B for each new volume.

Network ID:
`50ef22f1b88e65f1f3cf948f107719c71994ab9fcebc19429411e2d4f5cb1f5c`.
Its exact subnet/gateway, labels, creation metadata and empty endpoint map were independently
observed after creation. No PostgreSQL service/container or persistent worker was created.

Four independently generated 256-bit secrets are stored only in `.local/phase3/`:
admin_password, observer_password, app_password and enrollment_key. Actual post-write checks
confirmed owned regular single-link files, mode 0600, directory 0700, strict format, receipt
fingerprints and Git exclusion. Pinned no-follow/nonblocking readers compared hashes against
the three fixed previous laboratory configurations without printing secret contents.
The new values are pairwise distinct and distinct from all compared legacy passwords/tokens.
No database was accessed to perform this comparison.

The private receipt HMAC was verified using the independent enrollment key. A receipt is
identity evidence, not authority for Gate 3. Complete operational output and intent/result
records are private. Public evidence excludes challenges, secret values/fingerprints, private
mountpoints, connection strings and receipt authentication material.

## Capacity and timing

| Sample | Filesystem available bytes |
| --- | ---: |
| Fresh preflight | 19134709760 |
| First admitted in-process sample | 19134500864 |
| After four volumes/network, in process | 19134386176 |
| Independent post-provision audit | 19134300160 |
| Final preservation check after tests/documentation | 19129729024 |

The full audit-window decrease is **409600 bytes**. This includes evidence writes and other
host activity; it is not attributed exclusively to Docker. Seven in-process samples were
retained. Their minimum was 19134386176 bytes, above 15 GiB and the unchanged 3 GiB hard stop.
Remaining final availability is about **17.82 GiB**, unreserved. The final whole-work-window
decrease was 4980736 bytes, including unit fixtures, evidence/documentation and other host
activity; it is not an isolated Docker allocation measurement.

The monotonic interval between the first admitted capacity sample and final in-process
capacity sample was **0.567800965 seconds**. It covers only that provisioning interval,
excluding interactive approval and earlier discovery. It is neither PostgreSQL startup time
nor RTO. WAL/archive/repository/recovery growth monitoring has not run against a database;
missing runtime measurements are not reported as zero. Duration/max_wal_size are not WAL bounds.

## Preservation and quality checks

| Inventory | Before | After |
| --- | ---: | ---: |
| Containers | 3 | 3 |
| Volumes | 4 | 8 |
| Networks | 7 | 8 |
| Images | 5 | 5 |

The three Phase 1/2 container IDs, states, creation/start/finish metadata, restart policies/
counts, mounts and networks are identical. They remain exited. All four previous volumes,
including Oracle data, and all seven previous networks retain their complete inspected
metadata; no unrelated image was removed. No financial SQL query or byte-for-byte database
comparison was performed. Original Compose/planner locks remain, and planner `--execute`
still refuses with exit 2 and executed=false.

The newly executed post-provision safe suite passed **1023 tests in 3.32s**, zero failed and
zero skipped. These are separate executions, not an added total of 2046 distinct tests.
Ruff passes and 66 Python files pass format. Syntax, JSON/JSONL, Markdown references,
dependency consistency, source preservation, actual-secret exclusion and diff results are
linked in the evidence. Temporary unit directories are unique, private and retained; pytest
cache and bytecode output were disabled. Real provisioning is observed independently of mocks.

One auxiliary result-recording attempt failed to parse a terminal prompt prefix. It was
corrected while reading the existing successful log; no provisioning command was repeated.
The original CLI exit 0, native receipt and independent post-audit established completion.
The failed recording attempt is retained separately. No operational timeout or uncertain
resource creation occurred, and no abort hold required clearance.

## Scope, files and next authorization boundary

Current implementation: phase3_control.py, phase3_provision.py, scripts/phase3_provision.py,
backup_process.py's exact read-only IP allowlist, unit infrastructure isolation and focused
provisioning tests. Current architecture/security/testing/limitations and engineering log
point to this report. Earlier preparation files remain pending in Git alongside these
changes; historical evidence is preserved. The evidence includes the reviewed change list.
No staging, commit, push, merge, PR or main modification occurred.

Gate 2 enrolls Docker metadata only. It does **not** establish worker-side mounted device/
inode identity, PGDATA ownership/emptiness, UID/GID access or PostgreSQL authentication.
Those require the reviewed Gate 3 permission/startup mechanism. No new volume is mounted
yet; no application/observer/admin role has been created. Docker administrator trust and
metadata TOCTOU limits remain; HMAC receipts cannot constrain a hostile host administrator.
All storage is on the same host/filesystem, with no off-host backup or host-loss protection.

Stop here. Gate 3 preparation/review must precede separate explicit permission to initialize
and start only the isolated primary. This report requests no startup and grants none.
Stanza-create/check, actual WAL archiving, backup, BK-01 independent restore, RPO/RTO and
PITR remain **NOT VERIFIED / NOT RUN**. No Phase 4/5 or automatic Phase 3C progression.
