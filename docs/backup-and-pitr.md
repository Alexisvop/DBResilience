# Physical backup and point-in-time recovery (Phase 3)

Status (2026-12-05): **verified once each on one host with synthetic data:** real WAL
archiving, full backup + `verify`, BK-01, PITR-01, PITR-02 and the visible archive failure
([evidence](evidence/pitr/README.md)). These are single observations, not benchmarks.
The design contracts (target semantics, restore safety, RPO/RTO method) are in
[Phase 3 architecture](phase3-architecture.md). The first, gated implementation is archived
in [docs/archive/phase3](archive/phase3/README.md).

## Lab layout

Compose project `dbresilience_pitr` ([compose.pitr.yaml](../compose.pitr.yaml)), independent
of every other DBResilience project.

| Resource | Purpose |
| --- | --- |
| `primary` service, `127.0.0.1:55437` | PostgreSQL 18.6 primary with real WAL archiving |
| `recovery` service (profile `recovery`), `127.0.0.1:55438` | Starts only from a restored PGDATA |
| `dbresilience_pitr_primary_data` | Primary PGDATA (`/var/lib/postgresql/18/docker`) |
| `dbresilience_pitr_repository` | pgBackRest repository (`/var/lib/pgbackrest`) |
| `dbresilience_pitr_wal_archive` | WAL archive (`/var/lib/pgbackrest/archive`) |
| `dbresilience_pitr_recovery_data` | Restore target (`/var/lib/postgresql/18/recovery`); disposable, must be empty before a restore |
| `pitr02-copy`, `pitr02` services (profile `pitr02`) | PITR-02 only: copy the repository, then recover from the damaged copy; no network |
| `dbresilience_pitr_pitr02_repository`, `..._pitr02_wal_archive` | Disposable repository copy for PITR-02 |

Image `dbresilience-pitr:pg18.6-pgbackrest2.60.0` is built from
[infra/pgbackrest/Dockerfile](../infra/pgbackrest/Dockerfile): the pinned
`postgres:18.6-bookworm` digest plus `pgbackrest=2.60.0-1.pgdg12+1`. Configuration, the
initialization script and the Phase 1 schema are copied into the image. The containers
therefore mount no host path. `.dockerignore` limits the build context to
`infra/pgbackrest/` and `sql/001_schema.sql`.

Decisions:

- **Same schema and roles as Phase 1.** The lab marker records project `dbresilience_pitr`.
  The Phase 1 `Config`, connector, transfer service and integrity checks work unchanged
  with `DBR_ENV_FILE=.local/pitr/.env`.
- **Real archiving.** `archive_command` is
  `pgbackrest --stanza=pitr archive-push %p`. A non-zero exit is returned to PostgreSQL,
  which retains the WAL and increments `pg_stat_archiver.failed_count`; it never reports
  fake success.
- **Administrator over the Unix socket via peer map.** Only the container's `postgres` OS
  user maps to `dbresilience_admin` (for pgBackRest backup/check). Every TCP login uses
  SCRAM-SHA-256.
- **Recovery cannot silently initialize.** The `recovery` service runs `postgres` directly,
  without the official entrypoint. An empty volume therefore fails instead of running
  initdb. It mounts the repository read-only and forces `archive_mode=off`.
- **Data checksums** are enabled at initdb (`--data-checksums`).

## Setup (authorized operator steps)

```bash
.venv/bin/python scripts/setup_env.py --env-file .local/pitr/.env --project dbresilience_pitr --port 55437
C="docker compose --env-file .local/pitr/.env -p dbresilience_pitr -f compose.pitr.yaml"
$C config --quiet                 # never print the expanded configuration
$C build primary
$C up -d --wait --wait-timeout 180 primary
$C stop primary                   # graceful; stop_grace_period 2m
```

Do not connect over SQL before the healthcheck reports `healthy`. Do not stop the
container during first initialization. The Stage C incident showed that a stop sent then
can be discarded, and that a premature connection can be misclassified.

## Verified on 2026-12-05 (Milestone 1)

[Evidence](evidence/pitr-infrastructure/README.md). Image built; primary healthy on first
start; `RestartCount=0`.

- **Application role:** the connection passed the lab-marker check for
  `dbresilience_pitr`, and DDL was refused.
- **Server and cluster:** PostgreSQL 18.6, system identifier `7715837891726467115`,
  timeline 1. Checksums on, `archive_mode=on`, `wal_level=replica`, `fsync=on`,
  `synchronous_commit=on`, `full_page_writes=on`, SCRAM.
- **Archiving:** archive-push failed visibly with pgBackRest exit 103 (no stanza yet), and
  WAL was retained.
- **Authentication:** the peer map authenticated the socket administrator.
- **Native validation:** the real container and three volumes passed
  `backup_safety.validate_container` and `validate_volume`.
- **Shutdown:** fast shutdown with a shutdown checkpoint, exit 0.

## Controller (Milestone 2)

`scripts/run_pitr.py` ([`src/dbresilience/pitr.py`](../src/dbresilience/pitr.py)) has one
subcommand per step:

```text
status | up | stanza | seed | backup | bk01 | reset-recovery | pitr01 | pitr02 | archive-fail | down
```

- **Dry-run by default.** Without flags, every command except the read-only `status` prints
  its plan. Execution needs `--execute --confirm dbresilience_pitr`; any other confirmation
  is refused (exit 2) before anything runs.
- **Native checks before each mutation.** Before acting, the controller inspects the real
  container and volumes and validates them with
  [`backup_safety`](../src/dbresilience/backup_safety.py). It checks the project, role
  labels, loopback ports, approved named-volume mounts and the expected state.
- **Restore preconditions.** A restore also requires
  ([`recovery.prepare_restore`](../src/dbresilience/recovery.py)): no recovery container, an
  empty target checked inside a container, a verified backup whose `pgbackrest info`
  metadata matches the cluster identifier and stanza, archived WAL up to the target, and
  free space.
- **Disposable volumes only.** `reset-recovery` removes only `recovery_data` and the
  `pitr02_*` copies, after their labels are checked. The primary, repository and archive
  are never removed.
- **Run records.** Every execution writes a private record under `.local/pitr/runs/`
  (commands, exit codes, outputs, UTC and monotonic events). Raw `docker inspect` output is
  never written, because it contains the container environment and its credentials.
- **Exit codes:** 0 passed, 1 evaluated as failed, 2 refused by a guard, 3 command error.

## Timelines and restore points

Every restore stops with `--target-action=pause` and is never promoted, so the recovered
cluster stays on timeline 1, read-only, at the target. Promotion would create timeline 2;
this was not exercised. Named, time and LSN targets pass `--target-timeline=1` explicitly.
`immediate` stops at the backup's own consistency point, and pgBackRest 2.60 rejects a
timeline option for it (error 031). Restore point names must match
`phase3_[a-z0-9_]{1,48}`.

## Verified on 2026-12-05 (Milestone 2)

[Evidence](evidence/pitr/README.md), from one sequence of runs on cluster
`7715837891726467115`.

| Step | Observation |
| --- | --- |
| Archiving | Before the stanza existed, segment `…01` failed 18 times and was retained. After `stanza-create` + `check`, it was archived. |
| Full backup | `20261205-152708F` in 4.26 s: 48.4 MB of data, 3.8 MB in the repository (zstd). WAL `…05`, LSN `0/5000028`–`0/5000158`. Validated against `pgbackrest info`; `verify --set` passed. |
| BK-01 | `--type=immediate` restore into the empty volume. Recovery reached the consistency point and paused. Integrity passed, and accounts, transfer ids and ledger row count matched the pre-backup snapshot exactly. RTO 9.63 s (restore 1.73 s, startup to pause 6.85 s). |
| PITR-01 | Batch A (5 transfers, WAL `…07`), then restore point `phase3_pitr01_963fa5b1` at `0/8000090` (`…08`), then batch B (5). Synthetic damage: `TRUNCATE` of transfers and ledger on the primary (integrity then failed). The `--type=name` restore stopped at the point (`recovery stopping at restore point`) and paused. All 5 A transfers were included and all 5 B excluded; integrity passed and the data matched the snapshot taken at the restore point. RPO: 5 acknowledged transfers lost, over a 0.254 s client-ACK window. RTO 9.75 s. |
| PITR-02 | Segment `…07` was deleted from a disposable copy only; the original archive still holds it. Restoring from the copy to the same restore point failed visibly: `unable to find 000000010000000000000007 in the archive`, then `FATAL: recovery ended before configured recovery target was reached`, exit 1. The target was never reached or paused. |
| ARCH-FAIL | The archive directories were made unwritable inside the primary. Segment `…0A` failed with pgBackRest exit 104: `failed_count` 18→19, `archived_count` unchanged (no false success), and the segment stayed in `pg_wal` with its `.ready` file. After the exact modes were restored, it was archived within about 2 s, and `check` passed. |

**Findings and corrections during the run:**

- **BK-01, first attempt.** pgBackRest rejected `--target-timeline` with
  `--type=immediate` (error 031) during option validation, before writing anything. The
  option is now omitted for `immediate`, with a regression test.
- **PITR-02, first attempt.** With `hot_standby` (the default), PostgreSQL accepted
  read-only connections for about 35 ms at the pre-target state before the FATAL. The
  original criterion forbade any readiness, so that run is recorded as failed. The corrected
  criterion requires a non-zero exit, the FATAL line, and no target-reached or paused state.
  Consequence: during PITR, a readiness probe (`pg_isready`, a healthcheck) is not evidence
  that the target was reached. Check `pg_get_wal_replay_pause_state()` and the recovery
  log.

## Not yet verified

- Promotion after PITR and the resulting timeline switch.
- `time` and `lsn` targets: they are implemented and unit-tested, but were not run.
- Archive failure caused by a read-only *mount*. The experiment used directory
  permissions.
- Repeated runs, and RPO/RTO distributions. The figures above are single observations on
  one host, with a 512 MB memory limit and tiny synthetic data.
- Off-host repository copies. The repository shares the host's disk and failure domain.
- Backup retention and expiry: backups are never deleted by design (`--no-expire-auto`).
