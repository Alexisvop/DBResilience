# Streaming replication and controlled failover (Phase 4)

Status (2026-12-05): **REPL-01, REPL-02 and REPL-03 verified once each** on one host with
synthetic data. REPL-02 is rated PASS WITH LIMITATIONS: the specification asks for
repeatable measurements, and there is a single run ([evidence](evidence/replication/README.md)). This is a manual,
controller-driven failover in a two-node lab, not automatic high availability.

## Lab layout

Compose project `dbresilience_repl` ([compose.repl.yaml](../compose.repl.yaml)), independent
of every other DBResilience project.

| Resource | Purpose |
| --- | --- |
| `primary`, `127.0.0.1:55439`, `172.30.4.2` | PostgreSQL 18.6 primary, initialized by the official entrypoint |
| `standby`, `127.0.0.1:55440`, `172.30.4.3` | Streaming standby; initialized only by base backup |
| `dbresilience_repl_primary_data`, `..._standby_data` | One volume per node |
| `dbresilience_repl_lab`, subnet `172.30.4.0/28` | Fixed addresses, so `pg_hba` can name the standby |

Image `dbresilience-repl:pg18.6`: the pinned `postgres:18.6-bookworm` digest plus
[configuration](../infra/replication/). It adds no packages and mounts no host path.

Decisions:

- **Restricted replication role.** `replicator` has `LOGIN REPLICATION` and nothing else.
  `pg_hba` accepts replication only from `172.30.4.3/32` with SCRAM. It rejects every other
  replication connection, including through the published host port, and rejects
  `replicator` for normal databases. The application role keeps `NOREPLICATION`.
- **Standby initialization.**
  [`standby-entrypoint.sh`](../infra/replication/standby-entrypoint.sh) runs `pg_basebackup`
  (`--wal-method=stream --checkpoint=fast`, physical slot `standby1`) only on an empty
  volume. It refuses a non-empty directory that is not a cluster and never runs initdb.
  The replication password lives in a 0600 passfile, not in `postgresql.auto.conf`;
  `primary_conninfo` references the passfile.
- **Asynchronous on purpose.** `synchronous_standby_names = ''`. A commit is acknowledged
  before the standby has it, so a primary loss can lose acknowledged transactions. REPL-02
  measures that instead of assuming it is zero. `wal_log_hints = on` keeps `pg_rewind`
  possible for a later, manual reintegration.

## Controller

`scripts/run_repl.py` ([`src/dbresilience/replication.py`](../src/dbresilience/replication.py))
has one subcommand per step:

```text
status | up | seed | repl01 | repl03 | repl02 | down | reset
```

It reuses the PITR controller's run records and safety pattern:

- dry-run by default, and `--execute --confirm dbresilience_repl` to execute;
- before each step, validation of the containers (labels, image, loopback port, single
  named-volume mount, network) and of the volume labels;
- raw `docker inspect` output is never logged.

**One promotion path.** `promote()` calls `pg_promote` only when `promotion_guard()` returns
no reason. Every reason found is listed:

| Reason | Condition |
| --- | --- |
| `old_primary_running` | The old primary container is not stopped |
| `old_primary_not_isolated` | It is still attached to the lab network |
| `old_primary_reachable` | `pg_isready` from the standby to `172.30.4.2` gets any answer (accepting or rejecting) |
| `old_primary_port_open` | TCP `127.0.0.1:55439` accepts a connection |
| `standby_not_in_recovery` | The target is not a standby |
| `replay_behind_received` | The standby has not replayed all the WAL it received |

**No restart after failover.** After a failover, `up` refuses
(`lab_failed_over_old_primary_must_not_restart`): starting the old primary would create a
second writer on a diverged timeline. Only `reset` (destructive, confirmed) returns to a
fresh lab.

## Verified on 2026-12-05 (Milestone 3)

| Scenario | Observation |
| --- | --- |
| Initialization | Base backup and slot created. Standby in recovery and streaming from `0/3000000` on timeline 1. Same system identifier on both nodes. |
| REPL-01 | The primary is not in recovery; the standby is. A standby write failed with SQLSTATE `25006`. One `streaming`/`async` sender from `172.30.4.3`, receiver `streaming`, slot active. Single transfers became visible on the standby within 14–17 ms. With replay paused, 5 transfers were received but not replayed (5,256 bytes, same on both views) and invisible; after resume, the standby caught up in 23 ms. Integrity passed on both nodes, and the snapshots were identical. |
| REPL-03 | With the primary alive, the guard refused with all four fencing reasons. The standby stayed in recovery, and the primary still accepted writes. |
| REPL-02 | 3 s of synthetic load (140 acknowledged transfers), then `docker kill -s KILL` of the primary. The fencing sequence ran next: wait for `exited`, disconnect from the lab network, verify it is unreachable. Replay then drained, the guard returned no reason, and `pg_promote` moved to timeline 2. The first write on the new primary succeeded and integrity passed. Afterwards, the old primary is exited, isolated and unreachable: one writer. |

**REPL-02 measurements** (one run; controller-driven, so failure detection is not
included):

| Interval | Seconds |
| --- | --- |
| Kill → fenced (includes a 1 s pause to observe client failures) | 1.23 |
| Fenced → replay drained | 0.015 |
| Drained → promoted (mostly the 3.15 s reachability probe timeout; `pg_promote` ≈ 0.12 s) | 3.35 |
| Promoted → first validated write | 0.043 |
| **Total, decision → validated write** | **4.86** |

**RPO:** 0 of 140 acknowledged transfers lost, and 0 uncertain outcomes. This is a single
observation under light local load. Asynchronous replication can lose acknowledged
transactions when lag is larger at the moment of failure.

## Timelines and the old primary

Promotion ends recovery and selects timeline 2 (`selected new timeline ID: 2` in the
standby log). The old primary stays on timeline 1. It may also hold WAL the standby never
received: asynchronous replication gives no guarantee, even though none was observed
here. Restarting it as a primary would create split brain. Rejoining it as a standby of
the new primary requires either:

- `pg_rewind` (possible because `wal_log_hints = on`) against the new primary, then
  `standby.signal` and a new `primary_conninfo`, under verified conditions; or
- reprovisioning from a new base backup.

Neither is automated or verified here. The controller refuses to restart the old primary
instead.

## Not verified

- Repeated runs, and distributions of lag, RPO or RTO.
- Failover under heavier load or real network partitions. A network disconnect is not a
  partition between hosts.
- Synchronous replication and quorum.
- Old-primary reintegration (`pg_rewind`) and cascading standbys.
- Automatic failure detection: the RTO starts at the controller's decision.
- Replication-slot WAL retention when a standby is down for a long time.
