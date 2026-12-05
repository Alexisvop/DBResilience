# Phase 3B Gate 2 — Provisioning control and admission

Status: **safe preparation verified; provisioning NOT RUN**. Gate 2 requires new, explicit
human approval. This document does not grant it. Branch Fase_3, starting HEAD
`b7e14bf1aa451d73be79fe2f63c910d965121110`; approved merged baseline
`4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`. The index remains empty. Gate 1 and all historical
reports/evidence are preserved. [Sanitized evidence](../../evidence/phase3b-provisioning/README.md)
separates native read-only observations from synthetic tests.

## Current admission and preservation

Docker was already active: local Engine 29.9.2, Compose 5.6.1, default context, overlayfs
containerd snapshotter, Docker root `/var/lib/docker`. No daemon restart or configuration
change occurred. Arch Linux x86_64, kernel 7.2.11-arch1-1, existing CPython 3.14.8 environment.
Workspace, Docker and containerd share the same ext4 filesystem. The successful initial
preflight observed **19147554816 available bytes**, using statvfs/f_bavail (about 17.83 GiB).
The conservative 15 GiB admission passes at that instant. No space is reserved; other host
writers can consume it. The 10 GiB alternative is not selected. Recheck immediately before
every approved creation. Full monitoring thresholds remain unchanged in the
[runtime preparation contract](phase3b-runtime-preparation.md).

The three protected Phase 1/2 containers remain exited with their original IDs, restart
policies, restart counts, creation/start/finish metadata, mounts and networks. Four existing
volumes, including Oracle data, seven networks and five image identities match the Gate 1
inventory. No protected financial database was accessed. Metadata comparison is not proof of
byte-for-byte database preservation. Complete native identifiers and projections stay private.

Image content ID remains
`sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a`.
PostgreSQL 18.6 and pgBackRest 2.60.0 were verified in that immutable image during
[Gate 1](phase3b-gate1-report.md); no rebuild or new container probe was needed here.
Ports 55435/55436 had no listening socket. Names/ports are inspected, not reserved.

## Narrow execution boundary

`phase3_control.py` uses only the fixed local Unix socket. Linux peer credentials must identify
a root-owned daemon peer. HTTP requests use Engine API 1.56, finite monotonic deadlines,
bounded response buffers and cleanup of the owned socket/timer only. Deadline expiry cannot
prove remote cancellation. A submitted mutation with unknown completion latches a hold;
there is no automatic retry, deletion or request to stop a container.
See the [official Engine API reference](https://docs.docker.com/reference/api/engine/version/v1.56/).

GET discovery observes the daemon, native container/image/volume/network metadata and the
verified image. It discards container Config.Env before evidence persistence, bounds collection
size/time and rejects missing observations. Network inspection uses actual IDs. Static JSON,
labels or a resource name alone are not sufficient execution authority.

Only two POST endpoints are implemented: volume-create and network-create. They have exact
schemas, fixed project/names/roles/drivers, empty driver options and no host paths. Every
request must match the immutable, approved action body. The transport rejects foreign names,
repository UUIDs and labels even if present in a supplied plan. Container creation/start,
Engine exec, SQL and pgBackRest mutation are absent from this controller.

`scripts/phase3_provision.py` defaults to dry-run. `--execute` additionally requires a fresh
TTY challenge bound to the complete plan/source/daemon identity. The trusted operator/agent
must obtain explicit human Gate 2 approval before answering it. Approval is process-local,
single-use, expires after 60 seconds before consumption, and admits an ordered batch lasting
at most 180 seconds. Repeated/changed actions are rejected. Neither an environment flag,
operator JSON nor a historical receipt grants permission. The host/Docker administrator is
outside this accidental-targeting trust boundary; this is not a sandbox against that owner.

Before execution, rediscover resources and compare their entire projected baseline, current
source hashes, credentials absence, ports and conservative capacity. Check source/capacity
again between creations. Keep exclusive intent/outcome records. Unknown/failed operations
preserve partial credentials/resources and write a persistent abort-hold record, which blocks
later provisioning attempts pending review. No CLI timeout is treated as proof that the
daemon stopped working. Docker create-volume can return an existing object: require prior
absence, a new unpredictable creation nonce, exact post-create metadata and a second native
inspection. Docker administration can still race these checks; labels are not cryptographic
resource isolation.

## Exact proposed Gate 2 effects

Read resolved names from a fresh Compose model rendered with **all profiles**. This is static
configuration inspection, not service startup. The current definitions resolve to:

| Role | Native resource name | Planned effect |
| --- | --- | --- |
| Primary data | `dbresilience_phase3_pitr_primary_data` | Create one new local volume |
| Repository | `dbresilience_phase3_pitr_repository` | Create one new local volume |
| WAL archive | `dbresilience_phase3_pitr_wal_archive` | Create one new local volume |
| Recovery data | `dbresilience_phase3_pitr_recovery_data` | Create one new local volume |
| Network | `dbresilience_phase3_pitr_lab` | Create one new bridge; no attached containers |

Generate independent admin, observer, application and enrollment-signing secrets only after
approval: four new exclusive files under ignored `.local/phase3/`, 0600, directory 0700.
Generate 256-bit random values and reject internal reuse. Compare SHA-256 identities against
password/token fields in the three fixed existing Phase 1/2 private configurations, without
logging plaintext or changing them. This private comparison is part of the requested Gate 2
credential authorization; it has **NOT RUN**. Readers pin descriptors, validate parents,
ownership, permissions, file type/link count, use O_NOFOLLOW/O_NONBLOCK and bound reads.

Enroll a random repository UUID consistently in all new resource labels; each volume also
gets a unique enrollment UUID. A volume enrollment UUID is our marker, **not an immutable
Docker-provided volume ID**. Native local volumes are bound by daemon ID, exact name,
CreatedAt, mountpoint, driver/options, labels and subsequent worker observations. The private
receipt includes an HMAC, resources, source/plan identities and credential fingerprints.
Receipts are observations, never permission for a later gate.

Gate 2 does not initialize/chown volume contents or start a helper. Worker-side mount IDs,
inodes, ownership, PGDATA emptiness and marker files are **NOT VERIFIED** until a separately
reviewed permission/bootstrap mechanism is implemented before Gate 3. Volumes remain unused.
There is no startup-lock change, container creation, SQL, stanza/check, WAL generation,
backup or restore in Gate 2. The bridge is not an egress firewall and provides no off-host
storage protection. Separate volumes on this shared host do not survive complete host loss.

## Verification, attempts and remaining gates

The newly executed complete safe suite passed **1009 tests in 2.66 seconds**, zero failures
and zero skipped: 923 baseline plus 86 new provisioning/control cases. New tests cover exact
action binding, duplicate/stale grants, holds, foreign names/roles/repository IDs, native schema
and image rejection, output/deadline/cleanup failures, secret-bearing response projection,
FIFO/symlink/hardlink/mode/path rejection, credential reuse, capacity exhaustion, preservation
and a complete synthetic five-request provisioning sequence with receipt verification.
No real Docker POST, PostgreSQL connection or pgBackRest command ran in the tests.

Intermediate failed attempts remain private: an evidence-name validation defect was corrected;
a new fixture's missing import was corrected. A real read-only preflight correctly refused
an incomplete Compose model rendered without optional profiles; rendering all profiles passed.
None of these attempts created resources. The successful live CLI dry-run passed separately.

The original Compose exit-78 entrypoints and `phase3_plan.py --execute` refusal remain.
Gate 3 still requires a reviewed startup/permission worker, observer/application enrollment,
real SQL identity, actual monitoring and process ownership before requesting startup approval.
Gate 4 requires separate stanza/check/WAL permission; Gate 5 requires backup permission;
BK-01 requires **separate restore/startup/validation permission**. No later gate is authorized
by provisioning. Native archive/backup/restore and financial/RPO/RTO observations are
**NOT VERIFIED**. PITR-01/PITR-02 remain outside Phase 3B closure. This is not Phase 3B or
Phase 3 acceptance.

Reproduction templates (substitute a private evidence directory; no execute example grants
authorization):

```bash
docker compose --profile '*' --env-file /dev/null -f compose.phase3.yaml config \
  --format json --no-path-resolution > <private-run>/compose.json
.venv/bin/python -B scripts/check_phase3_configuration.py <private-run>/compose.json
.venv/bin/python -B scripts/phase3_provision.py --model <private-run>/compose.json
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m pytest -p no:cacheprovider tests/unit
.venv/bin/ruff check --no-cache src tests scripts
.venv/bin/ruff format --no-cache --check src tests scripts
git diff --check
```
