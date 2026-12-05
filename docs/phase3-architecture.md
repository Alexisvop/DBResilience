# Phase 3 physical backup and PITR architecture

## Current implementation status

As of 2026-12-05 the gated Phase 3B controller has been **retired**. Its code (bootstrap,
provisioning, transition, retirement, reconciliation, Recovery C, and the runtime, capacity
and process helpers) was removed from the tree. It remains in the private development history,
under the tag `phase3-gated-controller`. Its reports are indexed in the [Phase 3 archive](archive/phase3/README.md).
The Stage C primary stopped cleanly (exit 0); its container, network and image were removed on
2026-12-05, and its volumes are retained untouched as evidence.

The new Compose project `dbresilience_pitr` is built and verified (healthy primary,
authenticated SQL, real archive_command, clean shutdown); see [backup and PITR](backup-and-pitr.md).
Real backup, restore and PITR are **NOT VERIFIED**; they need the simpler controller; see the
[README roadmap](../README.md#roadmap-to-completion). The design below still applies: it
defines storage isolation, the restore safety contract, target semantics, the planned
BK-01/PITR-01/PITR-02 steps and the RPO/RTO method. The kept modules `backup_safety.py`,
`backup.py` and `recovery.py` (with their unit tests) implement those contracts. Sections
that name the removed `compose.phase3.yaml`, Stage 3A locks or gate permits describe the
retired implementation.

## Original Stage 3A design

Stage 3A implements configuration, command planning, guard contracts and safe unit tests.
The [safety remediation](archive/phase3/phase3a-remediation.md) records corrected guards and two capacity
scenarios; neither scenario authorizes runtime execution.
All real backup, archive, bootstrap and recovery experiments are **NOT VERIFIED**.
See the [stage report](archive/phase3/phase3a-report.md) for actual checks and evidence. This is not Phase 3
acceptance. Existing Phase 2 limitations in the [closure](phase2-closure.md) remain applicable.

## Isolation and storage

```mermaid
flowchart LR
    CLI[Host Python planner: dry-run only] --> P[Phase 3 primary]
    P --> D[(primary_data)]
    P --> R[(repository: backup metadata and physical files)]
    P --> W[(wal_archive: repository archive subtree)]
    R --> I[Repository inspection worker: read only]
    W --> I
    R --> T[Disposable recovery worker: repository read only]
    W --> T
    T --> V[(recovery_data)]
    CLI --> E[Private evidence: .local/phase3]
```

The arrows describe the proposed runtime, not created resources. The only implemented runtime
surface in 3A is planning and local validation. All Compose services have an entrypoint that
exits 78; there is no environment variable to unlock it. `--execute` is refused by the planner.
The Gate 2 adapter cannot start containers or operate PostgreSQL. Removing startup locks
requires a reviewed later change,
external technical audit and explicit target-specific execution authorization.

| Resource | Reserved identity | Storage / access |
| --- | --- | --- |
| Compose project | `dbresilience_phase3_pitr` | Fixed; no project override |
| Primary service/container | `primary` / `dbresilience_phase3_pitr-primary-1` | `127.0.0.1:55435` |
| Repository worker | `repository` / `dbresilience_phase3_pitr-repository-1` | Inspection profile, no network, read-only repository |
| Recovery service/container | `recovery` / `dbresilience_phase3_pitr-recovery-1` | Recovery profile, `127.0.0.1:55436` |
| Primary volume | `dbresilience_phase3_pitr_primary_data` | `/var/lib/postgresql`, PGDATA `18/docker` |
| Repository volume | `dbresilience_phase3_pitr_repository` | `/var/lib/pgbackrest` |
| Archive volume | `dbresilience_phase3_pitr_wal_archive` | Nested mount `/var/lib/pgbackrest/archive` |
| Recovery volume | `dbresilience_phase3_pitr_recovery_data` | `/var/lib/postgresql`, PGDATA `18/recovery` |
| Network | `dbresilience_phase3_pitr_lab` | Dedicated bridge; no egress firewall claim |
| Evidence | `.local/phase3/` | Private host directory; never a database bind |
| Stanza | `phase3` | One fresh primary identity per enrollment |

All resources carry `org.dbresilience.scope=phase3` and
`org.dbresilience.experiment=physical-pitr`. Service/volume role labels distinguish primary,
repository, archive and recovery. Compose supplies project/service/logical-volume labels.
There are no explicit shared container names, external networks/volumes, Docker socket mounts,
host namespaces, devices or privileged mode. The only proposed host file mount is Compose's
read-only secret from the exact ignored credential path. Database configuration is baked in.

The nested archive mount is one logical pgBackRest POSIX repository, not two repositories and
not an archive symlink. The repository volume holds `backup/`; the archive volume holds
`archive/`. Both must be present and consistently preserved. Do not mount only the repository
volume and accidentally archive into its underlying empty directory. The future runtime
adapter must verify the nested mount identity and both volume labels before each command.
Nested-mount permissions and pgBackRest behavior remain **NOT VERIFIED** on this host.

These volumes are separate from PGDATA but share a host and potentially a disk. They protect
the experiment from selecting primary PGDATA as a restore destination; they do not protect
against complete host loss, disk loss, host administrators or ransomware. There is no off-host
copy. Losing either archive or backup storage may invalidate the recovery chain. Independent
failure devices/off-host backup and encryption-at-rest require later design/authorization.

## Packaging decision and compatibility

Keep the existing official PostgreSQL pin:
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
Read-only local image inspection confirmed PostgreSQL package `18.6-1.pgdg12+2`,
`PGDATA=/var/lib/postgresql/18/docker` and volume `/var/lib/postgresql`.
The [official Dockerfile](https://github.com/docker-library/postgres/blob/e00e1bd34ec5c8a8e7ad89b273b3d42efaf6d5bc/18/bookworm/Dockerfile)
documents this PostgreSQL 18 layout. No new image was pulled.

pgBackRest [release 2.60.0](https://pgbackrest.org/release.html) is dated October 18, 2026;
its release notes document PostgreSQL 18 support since 2.55.0. The
[upstream release](https://github.com/pgbackrest/pgbackrest/releases/tag/release%2F2.60.0)
exists. The [official PGDG package index](https://apt.postgresql.org/pub/repos/apt/pool/main/p/pgbackrest/)
lists `pgbackrest_2.60.0-1.pgdg12+1_amd64.deb` for Bookworm. This establishes upstream
compatibility and package availability. Gate 1 subsequently verified local installation in
the pinned derived image; actual backup/restore compatibility remains unverified.

The proposed Dockerfile extends the pinned image and installs exactly
`pgbackrest=2.60.0-1.pgdg12+1` using the existing PGDG APT signing policy. It never disables
signature checking. Before a separately authorized build, inspect the package, dependencies
and maintainer scripts, verify the signed repository metadata through the trusted PGDG key,
and record resolved package versions. A checksum next to an artifact alone is not provenance.
No downloaded installer is executed in 3A. No host package is needed for this architecture.

| Choice | Assessment |
| --- | --- |
| Third-party prebuilt pgBackRest image | Adds publisher/provenance and version-verification work; none was independently verified here |
| Dedicated remote repository daemon | Adds SSH/TLS identities and process/network supervision without improving this same-host lab's failure boundary |
| pgBackRest in a small derivative of the existing PostgreSQL image | Selected: local physical backup and archive-push as the PostgreSQL OS user, one compatible package/runtime across workers |

The repository inspection worker uses the same derivative but never mounts primary PGDATA.
Backup commands run locally in the proposed primary, avoiding a remote backup manager.
The Dockerfile has no automatic Compose build. Its version-specific local image name,
`dbresilience-phase3:pg18.6-pgbackrest2.60.0-3a`, is a reserved tag and **not a verified image**.
`pull_policy: never` prevents implicit retrieval. There is no derived digest yet; none is
invented. Before runtime authorization, record a built image ID/digest, replace tag-only guard
matching with immutable enrollment and pin transitive packages/snapshot policy. A base digest
plus one exact APT package does not fully reproduce transitive dependencies.

## Backup and WAL decisions

`infra/pgbackrest/pgbackrest.conf` selects synchronous local archiving, two compression workers,
Zstandard, WAL checks/copy, page checksums and checksum-error rejection. Automatic expiration
is disabled. Retention-full=2 expresses a future policy only; no expiration or retention test
ran. Never remove the last valid backup or required WAL. Repository inspection has read-only
mounts; the primary requires write access to both repository volumes.

`postgresql.conf` sets wal_level=replica, archive_mode=on, fsync/synchronous_commit/
full_page_writes=on, and an archive_command that directly invokes pgBackRest archive-push.
Failure propagates to PostgreSQL. No fallback command acknowledges failed WAL. archive-async
is disabled and no archive-push queue drop limit is configured. The
[pgBackRest options](https://pgbackrest.org/configuration.html) explain the WAL-dropping
consequence of such a queue limit; that behavior is not acceptable for this lab.

PostgreSQL's archive_timeout=60s requests periodic WAL switching with activity; pgBackRest's
archive-timeout=60 bounds its check/backup wait. These are different settings, neither an RPO
guarantee. Early segment switches increase storage use. See
[PostgreSQL WAL settings](https://www.postgresql.org/docs/18/runtime-config-wal.html).

Local peer authentication maps only OS user postgres to phase3_admin in phase3_synthetic.
Other local and all TCP authentication use SCRAM. Bootstrap temporary-server behavior, that
peer map, repository ownership and socket access require actual verification after the gate.
Fresh volumes must be prepared with PostgreSQL-user ownership and restrictive permissions;
there is no host chmod/chown or automatic privileged init service in this implementation.

Future WAL-health evidence must include pg_stat_archiver archived/failed counts, last archived
and failed names/times and stats_reset, logs, PGDATA/pg_wal usage, repository/archive free
space, full WAL inventory, selected backup range and timeline history. `archive_health()`
retains cumulative failures and always reports continuity as NOT VERIFIED: min/max filenames
and one successful archive command cannot prove a continuous chain. `verify --set` validates
the backup and WAL for consistency; it does not by itself prove availability through a later
PITR target. Verify the complete target range and then perform a real restore.

When the archive is absent, read-only, full or permission-denied, archive-push must return
nonzero, PostgreSQL retries and required WAL accumulates in pg_wal. If primary storage fills,
the server can stop accepting work/fail; no WAL is discarded to preserve availability.
Stop the future experiment on storage alarms and preserve evidence. No disk-full injection,
manual WAL deletion or live permission change is authorized in 3A.

## Command planning and execution boundary

The `scripts/phase3_plan.py` CLI below was removed with the gated controller on 2026-12-05.
The same planners remain importable from `dbresilience.backup` (`backup_plan`,
`pgbackrest_args`). Historical usage:

```bash
.venv/bin/python -B scripts/phase3_plan.py stanza-create
.venv/bin/python -B scripts/phase3_plan.py check
.venv/bin/python -B scripts/phase3_plan.py full
.venv/bin/python -B scripts/phase3_plan.py info
.venv/bin/python -B scripts/phase3_plan.py repository
.venv/bin/python -B scripts/phase3_plan.py archive
.venv/bin/python -B scripts/phase3_plan.py verify --backup-label 20261026-120000F
```

The label above illustrates syntax only; no such backup is claimed. Backup plans use the
fixed stanza/config, full backups disable auto-expire, and verify requires an explicit full
backup label. `check` is marked state-changing because it can switch WAL. All plans report
`executed=false`, `dry_run=true`, `NOT VERIFIED`. `--execute` returns exit 2 in 3A, including
for read-only operations. There is no CLI restore shortcut accepting an arbitrary directory.
`prepare_restore()` is the importable, guarded preparation interface.

`bounded_probe()` accepts only PostgreSQL/pgBackRest version probes with a finite timeout and
scrubbed environment, reusing existing bounded child cleanup. Errors use fixed diagnostic
codes without stderr/credentials. It cannot run Docker, archive-push, backup or restore.
Arguments are consumed once, at most three words, and the validated immutable tuple is
passed unchanged to the runner. Malformed collections never reach the runner.
The future mutating supervisor must enforce monotonic budgets inside the container as well
as on the host: killing a Docker CLI does not cancel its remote job. On timeout, completion
is unknown; inspect job/lock/process state and retain all artifacts. Never automatically
retry a restore, delete a failed destination or announce success after a timed-out job.

## Restore safety contract

An unknown target is rejected before facts, filesystem, Docker or pgBackRest access.
The modeled gates require the exact project, stanza, major version, supported pgBackRest
version, fresh cluster system identifier, private repository UUID, primary container identity,
loopback publication, expected mounts, and recovery/repository/archive volume labels.
Protected Phase 1/2 cluster identifiers are explicitly rejected. The future enrollment must
also compare all protected identities and independent credentials without printing them.

Before creation, refuse any existing reserved container, volume or network, even if stopped
or renamed with matching project labels. After separately authorized preparation, bind the new
empty recovery volume to its immutable identity/creation receipt; never accept a pre-existing
volume merely because its name matches. No container is replaced. The primary is retained.

Restore destination is exactly `/var/lib/postgresql/18/recovery`, in the separate recovery
volume. Source `/var/lib/postgresql/18/docker` is never selectable. Verify empty destination,
current-user ownership, non-writable parent policy, no symlink in the path, no traversal and
adequate free bytes before work. Checks run inside the future recovery worker against its
verified mount; do not inspect Docker storage directories on the host. The final PGDATA must
have exactly mode 0700 or 0750. Ancestors retain their separate ownership/no-group/other-write
checks. Extra bind mounts,
socket mounts, writable recovery repository mounts and unapproved host paths are refused.
The sole normalized secret mount must come from `.local/phase3/admin_password`, never an
arbitrary host path.

`prepare_restore()` validates native info JSON, database/repository keys, cluster/major,
backup completion and WAL bounds, and requires explicit verified-backup/required-WAL/target
ordering observations. Its input dictionaries and booleans are **planning fixtures**, not
authenticated proof or authorization. The read-only adapter has mocked Docker/primary-identity
coverage but no live Phase 3 enrollment. Same-session operation checks, worker mount/inode
pinning and immediate guard revalidation are **NOT IMPLEMENTED**. Execution remains locked.
The guard functions
alone do not make a live restore safe. The host-side private credential check and the
container-side empty-directory check require different execution contexts in that adapter.
Mounted repository/archive path checks also inspect directory ownership, mode, symlinks and
read/search access without writing probe files; write access is an explicit check for the
future primary. Their unit fixtures cannot verify actual Docker volume permissions.
Native info must identify healthy repo 1 uniquely and bind the backup's database.repo-key
and corresponding stanza.db[] entry to it, matching command --repo=1. Missing, duplicated,
unhealthy or inconsistent repository metadata is refused.

Recovery uses explicit backup set, target and numeric timeline, `--no-delta` and
`--target-action=pause`, with read-only repository/archive mounts. Recovery startup must
select its own PGDATA, archive_mode=off, no primary_conninfo/standby.signal and correct
generated archive-get restore_command. A restored control file retains the original system
identifier; isolation is provided by different container/volume identities. Timeline changes
must be recorded; no automatic promotion or Phase 4 replication is included.

## Target semantics and planned experiments

Named points are preferred: create a unique `phase3_...` name once, after the base backup,
and record its returned LSN, UTC observation and timeline. Ensure the WAL segment containing
it and subsequent target evaluation records are archived before destructive simulation.
Numeric timelines must be actual integers in 1 through 4294967295, excluding booleans.
This does not prove ancestry or WAL compatibility; the future adapter must validate actual
history files and the required target range.
Names do not accept `--target-exclusive`. For time/LSN targets, inclusivity must be explicit;
the planner emits --target-exclusive only for those kinds. UTC time must end in Z.
Never use transfers.confirmed_at as a commit timestamp: the existing schema records
transaction start. ACK timestamps are client observations with scheduling/network delay.
See [pgBackRest restore options](https://pgbackrest.org/command.html) and
[PostgreSQL recovery targets](https://www.postgresql.org/docs/18/runtime-config-wal.html#RUNTIME-CONFIG-WAL-RECOVERY-TARGET).

BK-01 uses an explicitly selected full backup and `immediate/consistent` target to recover
to a consistent second cluster. PITR-01 uses name/time/LSN beyond the completed base backup.
A target before backup completion, an incompatible timeline or missing required WAL fails
closed. Target reached/paused state and exact UUID/ledger validation are required; a healthy
port alone is insufficient. Paused read-only validated readiness defines this lab's recovery
endpoint. Writable readiness would require a separate approved finalization and measurement.

All steps below are **PLANNED / NOT VERIFIED**:

1. A: bootstrap a fresh isolated Phase 3 primary with independent secrets/installation marker.
2. B–C: load only synthetic financial seed; capture exact initial balances/ledger/integrity.
3. D–E: create/check stanza; complete full backup; verify backup and archived WAL through target.
4. F: record UUID/payload and UTC client ACK for each acknowledged transfer; retain uncertainties.
5. G: create/record one unique named restore point, or unambiguous UTC target with inclusivity.
6. H: execute additional synthetic transfers and capture their exact UUIDs and effects.
7. I: simulate accidental destruction only in that disposable primary, retaining original observations.
8. J: provision an independent fresh empty recovery volume/worker after absence and identity checks.
9. K: restore the explicit set to the recorded target on the recorded timeline, repository read only.
10. L: start recovered PostgreSQL paused at target; verify target reached and exact included/excluded UUIDs.
11. M: validate nonnegative balances, conserved total, two signed ledger legs per transfer and balance/ledger agreement.
12. N: compare original seed/ACK/reference states and recovered exact rows; preserve both clusters.
13. O: finalize actual RPO/RTO evidence only after readiness and all integrity checks succeed.

PITR-02 initially uses fake files/metadata to demonstrate controlled refusal. Its future real
experiment must copy the repository to independent labeled disposable storage, remove a known
required segment only from that authorized copy, and request a target requiring it. A missing
optional timeline-history probe or WAL beyond the target is not sufficient. Require a bounded
diagnostic failure/unreached target and no successful recovery claim. Never edit the original
archive or the only valid backup. The real copied-repository adapter is not implemented in 3A.

## RPO/RTO and evidence methodology

`observed_rpo()` computes acknowledged UUIDs included/excluded from the recovered set and
keeps uncertain UUIDs separate. The optional time figure is the window from last recovered
client ACK to latest recorded ACK, not exact server commit-time loss. It is null when no
acknowledged transaction can be matched. Report clock/collection uncertainty, target-induced
exclusions, later acknowledged losses and any reconciliation gaps. Do not infer zero RPO
from a successful base backup, archive setting, or empty test fixture.

`observed_rto()` requires same-process monotonic events and successful readiness/integrity:
decision → restore start → restore finish → startup/readiness finish → validation finish.
Report decision/preparation, restore, startup, validation and total decision-to-validation
seconds. Backup duration precedes recovery and is separate; detection-to-decision is separate
if measured. Readiness alone cannot end RTO. A process restart or broken clock invalidates
the monotonic interval; never subtract monotonic values from different processes/boots.

Each future run needs immutable private artifacts: scenario/run/seed, exact executed source
hashes and versions, image/package identities, UTC event sequence plus monotonic observations,
backup label/start/stop/duration, repository UUID/volume identities, source/recovered system
identifier and timeline, relevant WAL/LSN/target, target inclusivity/action, complete original
and recovered financial rows, expected/observed balances, included/excluded/uncertain UUIDs,
ledger audit, archive diagnostics and command outcomes. Record recovery decision UTC, restore,
startup and validation UTC separately. Use null for unmeasured values. Publish only reviewed
sanitized derivatives with hashes. No measurement in these unit tests is experimental RPO/RTO.

## Private configuration, failures and cleanup

`.local/` is already ignored. Keep `.local/phase3/` mode 0700 and secret/receipt/evidence files
0600, regular, owned, exclusively created and without symlinks/hardlinks. Reuse the existing
descriptor-based private creation utility. The tracked
placeholder `infra/pgbackrest/private-config.example` (removed 2026-12-05) contained no secret. No Phase 3
credentials have been generated; actual independent app/admin/token generation and protected
secret comparison are deferred to an authorized bootstrap. Never log DSNs, password contents,
expanded secret environments or secret-bearing exceptions. Compose uses a password file,
not an interpolated password. Docker administrators remain trusted host administrators.

Failures preserve incomplete recovery data, repository state, locks and command output for
diagnosis. No automatic cleanup, expiration, container recreation, down -v, prune, WAL
deletion or host permission change exists. A retry needs a new reviewed recovery identity or
explicit disposition of the failed target; fixed identities are intentionally single-use
until reviewed. This does not authorize overriding the project to bypass collisions.

Host psql/pgBackRest are optional. If a host client is later required on Arch, use the
official `postgresql-libs` package through a separately authorized normal full-system package
transaction; do not initialize/start the host server. No host pgBackRest installation is
needed. Building the derivative installs only in a new image and still requires explicit
package/build approval. Docker services/groups/permissions remain unchanged.
