# Phase 4 replication and failover evidence (Milestone 3)

Run on 2026-12-05 UTC with `scripts/run_repl.py` against the isolated `dbresilience_repl`
lab: PostgreSQL 18.6, one primary and one asynchronous streaming standby, cluster
`7715847863374483499`. Every mutating step ran with
`--execute --confirm dbresilience_repl` after operator authorization. See
[replication and failover](../../replication-and-failover.md).

These files derive from the private run records in `.local/repl/runs/`. They exclude local
command lines, raw `docker inspect` output and the environment file. Local paths are shown
as `<repo>`.

| Scenario | Result | Files |
| --- | --- | --- |
| Build, primary start, standby base backup | passed | [up-1.json](up-1.json), [standby log](standby-log.txt) |
| Seed (10 accounts, 5 transfers), replayed on the standby | passed | [seed.json](seed.json) |
| REPL-01, attempt 1 | **failed** (controller query bug, see below) | [repl01-1.json](repl01-1.json) |
| REPL-01, attempt 2 | passed | [repl01-2.json](repl01-2.json) |
| REPL-03, promotion with the primary alive | passed (refused) | [repl03.json](repl03.json) |
| REPL-02, primary SIGKILL under load, fencing, promotion | passed | [repl02.json](repl02.json), [standby log](standby-log.txt), [primary log tail](primary-log-tail.txt) |
| Stop | passed | [down.json](down.json) |
| `up` after failover | refused (`lab_failed_over_old_primary_must_not_restart`) | [up-2.json](up-2.json) |

All runs, in order, with UTC events and exit codes: [runs.json](runs.json).

## Notes for the reader

- **REPL-01, attempt 1.** Replication itself was healthy, and 10 of 11 checks passed. The
  sender check failed: the query used `client_addr::text`, which renders an `inet` with its
  mask (`172.30.4.3/32`), while the criterion expected the bare address. The query now uses
  `host(client_addr)`, with a regression test. Attempt 2 is a fresh, non-destructive rerun.
- **REPL-02 timing.** Most of the 3.35 s between "replay drained" and "promoted" is the
  reachability probe: `pg_isready` from the standby to the old primary's address took
  3.15 s to time out, after the network disconnect. `pg_promote` itself took about 0.12 s.
  RTO is controller-driven, from the kill decision to the first validated write. It does
  not include the failure detection a real operator or monitor would need.
- **RPO.** In this run, all 140 transfers acknowledged before the kill were present on the
  promoted standby, and none was uncertain. Replication is asynchronous, so this is one
  observation, not a guarantee: a larger lag at the moment of failure can lose
  acknowledged transactions.
- **Old primary.** It was killed (exit 137, no shutdown checkpoint) and disconnected from
  the lab network. It has not been restarted: its timeline 1 diverges from the new
  primary's timeline 2.

Integrity: [artifacts.sha256](artifacts.sha256) (`sha256sum -c artifacts.sha256` from this
directory).
