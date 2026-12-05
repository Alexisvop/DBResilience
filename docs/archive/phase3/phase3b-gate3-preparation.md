# Phase 3B Gate 3 preparation and reboot reconciliation

Status: **prepared for independent review; execution NOT AUTHORIZED / NOT RUN**.
Inspection: 2026-10-28 UTC, 2026-10-27 local time. This report supersedes the current
blocker in the preserved [reboot preflight](phase3b-gate3-preflight.md); it does not rewrite
that historical result. Phase 3B acceptance, BK-01 and PITR are not established.

## Verified baseline and reconciliation

Branch Fase_3; HEAD and origin/Fase_3 b7e14bf1aa451d73be79fe2f63c910d965121110;
origin/main 4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f. Existing authorized uncommitted
Gate 2 files were preserved. Local main, the index and history were not changed.

Docker was already active; no start/restart/enable was executed. Engine 29.9.2, Compose
5.6.1, context default, kernel 7.2.11-arch1-1 x86_64, Python 3.14.8. The root-peer Unix
socket and daemon identity match Gate 2. The pinned image still has content ID
sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a.
No pull, rebuild or validation container was needed.

| Built-in bridge field | Historical Gate 2 | Current boot |
| --- | --- | --- |
| Id | c7a663f18ed9ffb33550793514ded634b57f64e0abc17352f2557fb4cd301483 | 88fabe0fe096c86a0fe7c5893525c04d753f10a9034e3b076cbf380c34a2dba1 |
| Created | 2026-10-26T17:14:44.274967145-06:00 | 2026-10-27T19:22:13.120510513-06:00 |

The current boot journal records Starting up at 19:22:12.450049 and completed initialization
at 19:22:13.285639, in the same systemd invocation. Bridge creation falls inside that
interval. Driver bridge, scope local, built-in default_bridge=true, docker0, all IPAM fields
(172.17.0.0/16, gateway 172.17.0.1), options, labels and empty endpoint map match. The kernel
docker0 address/prefix and route agree. All other networks and protected resources match.
Within the trusted Docker administrator boundary, these observations establish legitimate
default-bridge recreation at daemon startup, rather than substitution of a custom bridge.

The new validator accepts only Id/Created for this empty built-in bridge after checking
native observations, current boot/invocation journal provenance and immutable historical
digest. It refuses any other field, custom network, volume, image or container change.
The generic preservation guard remains strict. JSON alone cannot authenticate discovery
or grant execution. Missing history/provenance or an unexpected daemon/context fails closed.
This reviewed restart allowance is not permission to reconcile arbitrary future changes.

Historical canonical inventory SHA-256:
166c7a23a62417b73728ad02fc49c0c176bebfc4d934c39b627ec9119a8b150b.
Separate current canonical inventory SHA-256:
96692b9b8ec61fa652825694991e26897e519143a663a501458fe250bdc320f4.
Original snapshots are unchanged; new provenance, timestamps and hashes are retained privately.

## nftables investigation

The journal errors concern deletion of absent ip/ip6 docker-bridges tables during daemon
startup (No such file or directory); initialization subsequently completed. Unprivileged
ruleset inspection lacked CAP_NET_ADMIN and sudo -n required a password. No firewall rule,
NetworkManager setting, host route or daemon configuration was changed.

The operator supplied a screenshot of sudo nft -j list ruleset. It visually shows ip nat
and filter DOCKER chains, the Phase 3 bridge interface and its subnet. This supports the
presence of rules after startup; it is **not** a parsed complete JSON capture, connectivity
test or proof of traffic isolation. The full ruleset and actual network behavior remain
NOT VERIFIED. No claim is made that the startup warnings prove a broken firewall.

## Gate 2 resources and preservation

Exactly four enrolled volumes remain: dbresilience_phase3_pitr_primary_data,
dbresilience_phase3_pitr_repository, dbresilience_phase3_pitr_wal_archive and
dbresilience_phase3_pitr_recovery_data. Driver, creation metadata, mountpoint, labels and
repository identity match the authenticated receipt. No volume was mounted, initialized,
chmodded, deleted or recreated by this preparation. Their real in-container permissions
and emptiness must be checked by the approved bootstrap worker before its first write.

Network dbresilience_phase3_pitr_lab retains ID
50ef22f1b88e65f1f3cf948f107719c71994ab9fcebc19429411e2d4f5cb1f5c,
172.30.3.0/24 gateway 172.30.3.1, with no endpoints. Ports 55435 and 55436 are available.
Private admin/observer/application/signing files and Gate 2 HMAC/hash bindings were checked
without displaying values; 0600 files, 0700 directory, single links and Git exclusion hold.
The bootstrap permit does not exist. No new credential was generated or changed.

Final inventory remains 3 containers, 8 volumes, 8 networks and 5 images. All three historical
laboratories remain exited, restart count zero, with identical inspected metadata. Original
PostgreSQL volumes and Oracle volume metadata match. No financial contents were accessed;
metadata comparison does not establish byte-for-byte database preservation.

## Prepared startup contract

The original compose.phase3.yaml and stage3a-lock.sh remain unchanged and exit 78. The old
phase3_plan.py --execute still refuses execution. A separate primary-only controller defaults
to dry-run. It cannot create volumes/networks, stop/restart/delete containers, run arbitrary
exec commands, build/pull images or operate pgBackRest. Its only mutating native requests are
one exact create and one start for the newly returned owned primary ID.

Execution requires prior human Gate 3 approval followed by a fresh interactive challenge
bound to the exact source/Git hash, daemon, native inventory, receipt and immutable request.
Approval is single-use and ordered; stale/replayed approvals or source/resource changes are
refused. A CLI flag, receipt, label, JSON file or environment variable alone cannot unlock
startup. A Docker/host administrator remains trusted and can bypass application controls.

The planned container is dbresilience_phase3_pitr-primary-1, project dbresilience_phase3_pitr,
service primary, on the enrolled network only, immutable image ID, restart=no and host port
127.0.0.1:55435. It mounts only primary_data, repository and nested wal_archive, with NoCopy.
Recovery data is verified but never mounted. It uses a read-only root filesystem, private
IPC/PID/network namespaces, 512 MiB memory, 128 MiB shm, 128 PIDs, bounded local logs and
small tmpfs mounts. Privileged mode, Docker socket and host namespaces are absent.
Capabilities drop ALL then add CHOWN, DAC_OVERRIDE, FOWNER, SETUID and SETGID only for root
permission setup and official gosu transition; no-new-privileges remains enabled.

Reviewed host source files and three credential sources are mounted read-only. No password
is placed in Docker Env, command arguments, plans or public evidence. The worker validates
short-lived exclusive permit, kernel mount roots, fixed paths, root ownership, permissions,
canonical paths and empty destinations; it pins directory descriptors and verifies inodes.
It then retains an attempt marker, sets only these new roots to 999:999/0750 and creates
18/docker as 999:999/0700. Partial attempts are preserved and cannot be retried automatically.
The recovery path 18/recovery is untouched. Empty-directory checks use a constant marker,
reject newline-only filenames and propagate find errors; five focused regressions cover this.

Secrets are copied into a small container tmpfs with owner 999/mode 0600. Root writes a
read-only inode/mode attestation for the observer. The wrapper then execs the **official
docker-entrypoint.sh postgres**, preserving initialization, temporary server and gosu
semantics. The initdb.d script must remain **0644, non-executable**, so the official
entrypoint sources it with docker_process_sql available. It is not a direct postgres launch
against an empty directory. See the [official entrypoint source](https://github.com/docker-library/postgres/blob/e00e1bd34ec5c8a8e7ad89b273b3d42efaf6d5bc/docker-entrypoint.sh).

Initialization uses SCRAM for local/host auth and the pinned custom HBA/ident files. Only
OS postgres may peer-map to phase3_admin for the dedicated database. fsync, synchronous_commit
and full_page_writes remain on; wal_level=replica, archive_mode=on. Atomic init SQL creates
independent restricted phase3_observer and phase3_app logins, the immutable enrollment row
and a narrowly scoped SECURITY DEFINER observation function with fixed search_path.
It does not install financial tables, seed data, transfer workload or Phase 4 features.
The observer receives no general file-reading, role-management or monitoring role membership.

Readiness checks exact Docker identity/mounts/security settings/publication, PostgreSQL
18.6, fresh system identifier/timeline, enrollment, data/HBA/ident paths, durability,
SCRAM password storage and restricted role flags/memberships. Observer and application
authentication must succeed; an intentionally invalid observer password must fail. Normal
verification uses the observer, never administrator credentials. SQL errors are sanitized.
No service fallback exists. None of these SQL/mounted-volume checks has run on PostgreSQL yet.

## Archive authorization and monitoring boundary

Gate 3 must not invoke archive-push. The authorized wrapper explicitly overrides
archive_command with phase3-archive-gate.sh. Without a separately issued root-owned Gate 4
permit it exits 78, reports failure and leaves WAL available for PostgreSQL retry. It never
reports fake success, drops WAL or invokes pgBackRest in Gate 3. A future authorized archive
command selects stanza phase3/repo 1; no Gate 4 permit installer is implemented here.
The original locked image/Compose archive configuration is not silently changed.

Consequently archiving is intentionally **HELD**, not healthy or durable in Gate 3.
Archive failures can be expected and must be recorded. WAL accumulation can exhaust storage;
archive_timeout, max_wal_size and a duration limit are not hard WAL bounds. The behavior of
nonzero archive status is documented by [PostgreSQL continuous archiving](https://www.postgresql.org/docs/18/continuous-archiving.html).

The controller has bounded native/SQL deadlines and no automatic retry after unknown create
or start completion. Client timeout does not establish remote cancellation. Artifacts and
the container remain for reconciliation; no signal, delete, reset or retry follows uncertainty.
Only temporary connection-refused/starting-up readiness observations are retried within the
120-second readiness interval. Failed authentication is not silently retried.

Before SQL becomes available, filesystem capacity and native startup state are observed;
local/generated WAL counters are recorded NOT AVAILABLE, never zero. This early init interval
has no complete live WAL collector and submits no further mutations. After readiness, SQL
observations plus native volume usage produce fresh samples and growth checks. Archive raw
bytes are zero only when SQL confirms empty archive/repository and native archive size is
zero. A nonempty archive fails closed pending the later Gate 4 raw-WAL collector. Nested
archive volume usage is not counted again as repository data.

The existing policy is unchanged: conservative admission 15 GiB; warning/block free space
4/3 GiB; local WAL warning/stop 768/1024 MiB; raw archive/generated WAL 384/448 MiB;
repository 448/512 MiB; recovery 1280/1536 MiB. Actual byte values, freshness <=1 second,
sample-gap and growth projections come from backup_capacity.py. No 10 GiB fallback,
retention expiration, cleanup or deletion is selected.

The CLI monitors for a finite **300-second** window, recording RAM, process state, WAL,
archive failures, repository/recovery usage and capacity. Missing/stale/unsafe metrics latch
a durable HOLD. At window end it also holds future work for review. **HOLD does not stop
PostgreSQL, cancel remote initialization, reserve capacity or provide a permanent watchdog.**
The future operator must remain present and arrange continued approved monitoring or a
separately authorized graceful shutdown; this preparation does not grant that shutdown.

## Capacity, tests and evidence

Prior reboot preflight available bytes: 19032711168. First read-only audit:
18985259008 bytes. Closing current-source plan/preservation check: 18968395776 bytes
(about 17.67 GiB), above 16106127360-byte admission by 2862268416 bytes.
The roughly 61 MiB interval delta includes tests/evidence and other shared-host activity;
it is not attributed entirely to this work. Workspace, Docker and containerd remain on the
same ext4 device. Available RAM in the audit was 2920689664 bytes; swap 4294963200 bytes unused.
These are observations, not reservations or guarantees for a later run.

The complete new safe run passed **1111 tests in 2.96s**, zero failures/skips, exit 0:
1023 existing cases plus 16 reconciliation, 69 bootstrap and 3 static-source regressions.
Tests use synthetic Docker/SQL metadata, fake transports and temporary credentials only.
They cover changed subnet/gateway/driver/options/labels/endpoints, custom network/volume/
protected container identity, missing history, wrong daemon/context, unauthorized/replayed
approval, timeout/unknown outcome, mounts, credentials, role/settings/identity observations,
storage gaps and monitoring holds. Shell workers are tested for refusal without permits;
no mock or syntax check proves successful real initdb/entrypoint interoperability.

Ruff lint and format passed (71 Python files). The real default bootstrap dry-run passed
without mutation. Python AST passed for 71 files; Bash syntax for 8; JSON/JSONL for 210
public files and the relevant private records at each recorded check. Relevant Markdown verification
covered 12 documents and 102 local references. Dependency consistency, exact secret/prefix
and legacy raw-secret hash scans passed, as did git diff --check. The original 407 evidence
files and the later Gate 2/preparation manifests match their historical hashes. Compose
all-profile rendering and the extended static checker passed without creating resources.
The old planner --execute refused with expected exit 2, executed=false.
Full outputs, exit codes, durations, commands and hashes are indexed in
[the sanitized evidence directory](../../evidence/phase3b-gate3-preparation/README.md).
Earlier fixture failures (temporary filesystem below 15 GiB, then Mock lacking context
manager support) and a lint line-length failure were corrected without lowering policy.
The captured earlier 1066- and 1106-case runs and lint failure remain separate. Initial focused terminal
diagnostics were not all captured as independent files; they are not represented as full logs.

## Exact next gate, requiring separate authorization

After independent review, refresh native identities, credentials, ports, source hashes and
15 GiB admission. Review the default plan using phase3_bootstrap.py with the authenticated
Gate 2 receipt and immutable historical inventory. No command in this document authorizes it.

The separately approved execution would create one exclusive permit, create **one primary
container only**, verify its actual configuration before start, then initialize its new
primary PGDATA via the official entrypoint. It would change permissions in the three newly
mounted Gate 2 volumes, create the three database roles and enrollment, verify authentication
and identity, and monitor the finite window described above. Recovery is not mounted/started.
On failure, retain all files/container/volumes and signed/private evidence; no auto-cleanup,
restart or retry. Uncertain outcomes require explicit reconciliation before new work.

Gate 4 stanza/WAL activation, first backup and isolated restore each need independent review
and authorization. BK-01, PITR-01, PITR-02, RPO/RTO measurements and financial invariants remain
**NOT RUN / NOT VERIFIED**. Shared-host loss, Docker administrator trust, inspection TOCTOU,
early WAL-observation gaps, finite monitoring and unverified actual bootstrap are explicit
limits. Phase 4/5 are not implemented. No files were staged, committed or published.
