# Phase 3 PITR experiment evidence (Milestone 2)

Run on 2026-12-05 UTC with `scripts/run_pitr.py` against the isolated `dbresilience_pitr`
lab (PostgreSQL 18.6, pgBackRest 2.60.0, cluster `7715837891726467115`, stanza `pitr`).
Every mutating step ran with `--execute --confirm dbresilience_pitr` after operator
authorization. See [backup and PITR](../../backup-and-pitr.md).

These files derive from the private run records in `.local/pitr/runs/`. Command lines
containing local paths, raw `docker inspect` output (it includes container environment
credentials) and the environment file are excluded. Local paths are shown as `<repo>`.

| Scenario | Result | Files |
| --- | --- | --- |
| Primary start, settings | passed | [up.json](up.json) |
| `stanza-create` + `check` | passed | [stanza.json](stanza.json) |
| Seed (10 accounts, 5 transfers) | passed | [seed.json](seed.json) |
| Full backup `20261205-152708F` + `verify` | passed | [backup.json](backup.json) |
| BK-01 attempt 1 | **failed safely**: pgBackRest error 031 before writing | [bk01-1.json](bk01-1.json), [restore](bk01-1-restore.txt) |
| BK-01 attempt 2 (fixed options) | passed | [bk01-2.json](bk01-2.json), [restore](bk01-2-restore.txt), [server log](bk01-2-server-log.txt) |
| PITR-01 (restore point) | passed | [pitr01.json](pitr01.json), [restore](pitr01-1-restore.txt), [server log](pitr01-1-server-log.txt) |
| PITR-02 attempt 1 | **failed** by the evaluator (criterion corrected, see below) | [pitr02-1.json](pitr02-1.json), [server log](pitr02-1-server-log.txt) |
| PITR-02 attempt 2 | passed | [pitr02-2.json](pitr02-2.json), [restore](pitr02-2-restore.txt), [server log](pitr02-2-server-log.txt) |
| ARCH-FAIL | passed | [archive-fail.json](archive-fail.json), [primary log](archive-fail-primary-log.txt) |
| Disposable-volume resets, stop | passed | `reset-recovery-{1,2,3}.json`, [down.json](down.json) |

All runs, in order, with UTC events and exit codes: [runs.json](runs.json).

## Notes for the reader

- **BK-01 attempt 1.** pgBackRest 2.60 rejects `--target-timeline` with `--type=immediate`
  while validating options, before touching the destination. `RecoveryTarget.options()` now
  omits it for `immediate`, with a regression test. Attempt 2 re-checked that the
  destination was empty.
- **PITR-02 attempt 1.** PostgreSQL failed visibly (exit 1, `FATAL: recovery ended before
  configured recovery target was reached`). Before that, it accepted read-only connections
  for about 34 ms at the pre-target state (`hot_standby` default). The original criterion
  forbade any readiness, so the evaluator marked the run failed. The corrected criterion
  requires: exit ≠ 0, the FATAL line, and no sign the target was reached or paused. The
  read-only window is reported as a finding (`read_only_window_before_failure`). Attempt 2
  ran from a fresh copy and empty volume.
- **PITR-02 scope.** The WAL segment was deleted only from a disposable copy
  (`pitr02_*` volumes). The original archive still holds it, which was checked read-only
  after the run.
- **RPO/RTO** are single observations on one host, not benchmarks. RPO is the client-ACK
  window of excluded transfers, not an exact commit-time loss. RTO uses monotonic time from
  the recovery decision to validated integrity.

Integrity: [artifacts.sha256](artifacts.sha256) (`sha256sum -c artifacts.sha256` from this
directory).
