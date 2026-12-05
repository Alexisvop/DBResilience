# Phase 3B Gate 1 — Image build and non-operational verification

Validation date: 2026-10-27 UTC. Verdict: **PASS WITH LIMITATIONS** for Gate 1 only.
The dedicated image was built once and inspected without initializing or starting a database.
Phase 3 runtime stays **BLOCKED** by its existing locks and outstanding implementation gates.
BK-01, PITR-01, PITR-02, WAL archiving, physical backup, restore and actual RPO/RTO remain
**NOT VERIFIED**. [Evidence](../../evidence/phase3b-gate1/README.md) contains current results;
historical reports and captures were not rewritten.

## Baseline and preservation

Repository: Alexisvop/DBResilience. Branch Fase_3, starting HEAD/origin/Fase_3
`cd1d940a49253f7431e406aa5958edcd8dab0eab`. origin/main and the approved merged baseline:
`4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`. Local main remains
`a390c8da9a31dd3f1871b637493d6f59d1545195`. Initial worktree, index and untracked list were
clean; no interrupted operation was found. No branch switch, reset, staging or publication.
The master specification, Phase 3 reports, Dockerfile, Compose and application source remain
unchanged. Current changes are this report, an engineering-log entry and new evidence only.

Docker Engine/client 29.9.2 was already active; Compose 5.6.1, Buildx 0.38.1, containerd 2.4.2,
Arch Linux x86_64, kernel 7.2.11-arch1-1. Context default, local Unix Docker socket. No service
start, restart, enable or configuration/permission change occurred. The first sandbox bus query
was denied; approved read-only inspection established the actual state.

| Protected container | Full ID | Before / after |
| --- | --- | --- |
| dbresilience_lab-postgres-1 | dd402dfe6fce5d8e43662d8a93dededf6ba5d9ac5bc7587a7ddf3bceede56b87 | exited, code 0, PID 0 |
| dbresilience_fresh_phase1_20261024-postgres-1 | d28803f46f60322bdc82c0f1ec6c3d8de54b2b1e528460390787f05d745cae1c | exited, code 0, PID 0 |
| dbresilience_phase2_crash-postgres-1 | f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851 | exited, code 0, PID 0 |

Compose labels, image references/IDs, mount bindings, networks, creation/start/finish times,
restart counts/policies and projected state match the initial inventory. Protected projections
also match the previous private runtime-preparation capture. Restart policies are no, counts 0.
All four original volumes, including proyectoschamba_oracle_data, and all seven networks retain
their complete inspected metadata. All four pre-existing images are preserved. The two removed
centos-apo tags were absent before this work; this gate removed nothing.
Private inventories retain full creation timestamps, labels, volume mountpoints and network IDs.
Metadata preservation does not assert new financial-row verification; no database was queried.

## Package and base-image review

The unchanged Dockerfile uses
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
Read-only inspection and selected-file streaming export established Debian Bookworm/amd64,
PostgreSQL package 18.6-1.pgdg12+2, executable presence, postgres UID/GID 999:999, default PGDATA
`/var/lib/postgresql/18/docker`, official entrypoint and `/var/lib/postgresql` volume declaration.
The export was streamed, not stored as a second image or run in a container.

PGDG's signed InRelease, dated 2026-10-26 20:14:31 UTC, was verified with primary fingerprint
`B97B0AFCAA1A47F044F244A07FCC7D46ACCC4CF8`. The independently obtained official public key
matches the signing identity embedded in the pinned base image. The authenticated SHA-256 chain
is InRelease -> Packages.gz -> pgbackrest_2.60.0-1.pgdg12+1_amd64.deb. Actual artifact size:
500544 bytes, SHA-256 `f60e8abdebff781fc0ca9434ccb3c54a30f1bf6dfe70c69556f19fd08ac647f6`.
An HTML directory listing is not the authority for those bytes; the signed index and matching
download are. Installed-Size is 1274 KiB. Package controls/scripts were read before building.

The postinst prepares pgBackRest directories/default config and conditionally updates service
metadata; it does not initialize PostgreSQL. No downloaded script was executed on the host.
Reviewed package installation occurred only inside the explicitly authorized image build.
All declared dependencies except libssh2-1 were already installed in the base at sufficient
versions. APT ultimately installed exactly pgbackrest 2.60.0-1.pgdg12+1 and libssh2-1
1.10.0-3+deb12u1, with zero upgrades/removals. Full before/after package versions are retained.
The installed pgBackRest executable hash equals the binary in the authenticated package:
`d3a6d83569a76c1b85097e42b0d1ecd3c5855095296e78036e193f84ce095d6f`.

References: [official PGDG setup/key](https://www.postgresql.org/download/linux/debian/),
[pgBackRest release](https://pgbackrest.org/release.html), and the previously reviewed
[pinned upstream image source](https://github.com/docker-library/postgres/blob/e00e1bd34ec5c8a8e7ad89b273b3d42efaf6d5bc/18/bookworm/Dockerfile).
Version/installation checks do not prove backup or PITR compatibility in operation.

## Build admission

| Gate | Decision | Evidence |
| --- | --- | --- |
| A — Correct branch | PASS | Fase_3 and expected HEAD |
| B — No unexpected changes | PASS | Clean initial tree/index; unchanged tracked hashes at launch |
| C — Docker available | PASS | Active local Engine, no restart |
| D — Protected labs unchanged | PASS | Native labels/IDs and historical/current metadata comparison |
| E — Base verified | PASS | Existing fixed digest, platform, binary/package/account metadata |
| F — Package source verified | PASS | GPG signature and signed-index/artifact SHA-256 chain |
| G — No build credentials | PASS | Fixed environment, empty isolated Docker auth config, no secret/build-arg flags |
| H — Dockerfile reviewed | PASS | Existing bytes unchanged; package scripts/dependencies reviewed |
| I — Build headroom | PASS | Available >= full future budget plus 3 GiB peak allowance |
| J — Future reserve maintained | PASS | Entire 15 GiB retained separately from the build allowance |
| K — Private-free context | PASS | Exact seven regular files, hashes, no symlinks, 10240-byte tar |
| L — Runtime remains locked | PASS | Original CLI and Compose lock bytes unchanged |

The context contains only Dockerfile, pgbackrest.conf, recovery.conf, postgresql.conf,
pg_hba.conf, pg_ident.conf and stage3a-lock.sh at their original infra/pgbackrest paths.
No repository-root context, .local, .git, .env, credentials, receipts or financial data is sent.
Context SHA-256: `f34182421e7a75240f9a0ba9e42072efbed188667fa05fac221070b804782c96`.
Dockerfile SHA-256: `285175fe799bb70e877d0ffd37227dfdb43cd41f17f3becc1c00db70908cb7a5`.

Admission protects the **full 15 GiB future lab estimate**, rather than treating it as a build
budget. Required available capacity is 15 + 3 = **18 GiB**, using f_bavail, not root-reserved
f_bfree. The 3 GiB estimate includes 512 MiB APT indexes, 256 MiB dependency/unpack workspace,
768 MiB base snapshot reuse/duplication, 768 MiB snapshot/export metadata and 768 MiB safety.
It is based on the actual existing base, dependency inventory and authenticated small package,
not image tag names. It is **not a quota or reservation** against other host writers.
Sampling is once per second; a capacity/deadline breach stops submissions and requests SIGTERM
only for the owned CLI. Remote completion would remain unknown, with no retry or cleanup.
No cancellation signal was needed in this successful execution.

## Executed build and identity

One BuildKit build ran with linux/amd64, pull=false, plain logs, the unchanged Dockerfile and
stdin=context.tar. No privileged option, host mount, protected volume, automatic cleanup flag,
build secret or database credential was supplied. The empty private Docker config prevents
implicit client auth/proxy configuration. Exact argv/environment are in private build-command.json
and the [sanitized ledger](../../evidence/phase3b-gate1/commands.json).

Result: **exit 0**, observed supervisor duration **8.002828079999745 seconds**. Full build log
is retained; it records 10.5 MB of index downloads, 677 kB of package archives and 1666 kB of
additional package allocation. The base content was present, but BuildKit populated its own
snapshot cache; existing compressed layers did not imply zero additional filesystem usage.

Tag: `dbresilience-phase3:pg18.6-pgbackrest2.60.0-3a`.
Image ID / OCI index digest:
`sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a`.
Docker reports local RepoDigest
`dbresilience-phase3@sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a`.
No registry push occurred; this is a locally verified identity, not a published release.
All thirteen base rootfs layers remain the unchanged prefix of the derived image layers.

## Non-operational validation

Seven ephemeral containers ran only direct executable/version/file/package probes. Every
container was inspected **before** its command ran: image ID, exact entrypoint/argv, UID 999,
read-only root, cap-drop ALL, no-new-privileges, network none, private PID/no IPC namespace,
128 MiB memory, PID limit and automatic removal. No shell startup sequence was used.

An exact read-only 1 MiB tmpfs at `/var/lib/postgresql` masks the inherited VOLUME declaration.
It is neither a Docker volume object nor a host bind; native inspect and volume inventories
before/after each probe verify **zero Docker volumes created**. This avoids the anonymous
volume that an ordinary run of a VOLUME-bearing image could create. See
[Docker tmpfs semantics](https://docs.docker.com/engine/storage/tmpfs/).

| Probe | Actual result |
| --- | --- |
| Direct postgres --version | postgres (PostgreSQL) 18.6 (Debian 18.6-1.pgdg12+2) |
| Direct pgbackrest version | pgBackRest 2.60.0 |
| id postgres | UID/GID 999:999 |
| dpkg-query | 147 original packages unchanged; exactly two new packages |
| sha256sum | All six copied config/lock files match source; executable matches authenticated package |
| stat | Configs/lock root:root 0644; image repository directory postgres:postgres 0750 |
| readlink | Expected pgBackRest and PostgreSQL executable paths |

All seven containers were removed after their successful probe. No daemon/server, initdb,
PGDATA initialization, SQL, stanza or backup operation ran. PostgreSQL --version is an
executable inspection, not server startup. Future mounted repository/archive permissions,
recovery volume ownership and bootstrap authentication remain NOT VERIFIED.

The image retains the official entrypoint and default CMD postgres, with the lock file present.
**Operational locks are in Compose and the CLI**, not a new standalone image entrypoint.
Compose still selects the exit-78 lock; the CLI still refuses --execute with exit 2. No lock
was removed or overridden for an operational service. Bare/default image startup remains
unauthorized; the permitted probes used explicitly reviewed immutable entrypoints.

## Storage measurements

Workspace, Docker root `/var/lib/docker` and `/var/lib/containerd` share ext4 device
`/dev/nvme0n1p5`. Driver overlayfs, containerd snapshotter. Total filesystem 116426747904 bytes.

| Observation | Available bytes |
| --- | ---: |
| Initial approved storage preflight | 20135542784 |
| Immediately before build | 20118487040 |
| Immediately after build, supervisor sample | 19645128704 |
| Minimum observed one-second build sample | 19626807296 |
| Final post-validation df sample | 19643564032 |

Observed build-window filesystem increase: **473358336 bytes**. Largest sampled decrease:
**491679744 bytes**. The sampler does not prove a continuous peak; deltas also include unrelated
host activity and evidence writes. Final free space is about **18.29 GiB**, above the 15 GiB
future budget. Capacity remains eligible at this instant, not reserved or runtime authorization.

Docker final accounting: five images, 3.719 GB; original volumes 3.396 GB; original container
layers 98.3 kB; BuildKit cache 627.6 MB, largely shared. The derivative reports about 627 MB,
623.5 MB shared and 3.024 MB unique. Do not add full base/derived image sizes or shared build
cache as independent physical allocations. No cache/image/volume was deleted.

## Checks, limitations and next gate

The **new** complete safe unit run passed **923 tests in 1.51s**, zero failed/skipped. No test
case was added and no historical result is counted as a new execution. Integration/restart/
crash/Phase 2 runtime flags remained disabled. Ruff lint passes; Python format passes for
62 files. Syntax/JSON/reference/privacy/preservation and diff-check details are in the evidence.
Historical Markdown captures are preserved; Python formatting is scoped to src/tests/scripts.

Read-only helper assumptions about optional image fields, the published gzip index and small
image layers were corrected during inspection; original diagnostics/source snapshots remain
private. None was a Dockerfile or protected-resource change, signature failure or failed build.
No build or ephemeral probe was retried. Public evidence is sanitized; private metadata remains
under .local/phase3b-gate1/. No actual private credential was read or disclosed.

Remaining gates: independent external review; reviewed provisioning/identity receipts and
observer bootstrap; worker mount/inode guards and permissions; in-container operation ownership,
deadlines/cancellation; real WAL/space/error collectors and abort hold. Transitive packages are
recorded but repository sources are not snapshot-locked for future identical rebuilds.
Before any new resource/startup permission, recheck capacity and reserved-name/port absence.
Permission for this build/probe **does not authorize** provisioning, PostgreSQL startup,
stanza/check/WAL generation, BK-01, restore or PITR. Each needs a separate reviewed gate.

**NOT RUN:** Compose up/down; Docker volume/network creation; PostgreSQL server initialization,
startup or connection; financial queries/writes; roles/databases creation; stanza-create/check;
archive-push; physical backup/restore/PITR; WAL mutation; crash/SIGKILL; protected-resource stop;
host package changes; prune/deletion; Phase 4/5; Git stage/commit/push/merge/PR.
Independent technical review remains required at this checkpoint. Phase 3 is not complete.
