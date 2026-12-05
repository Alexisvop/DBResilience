# Recovery C closure: observed final shutdown and secret scan

Date: 2026-12-05 UTC. Branch Fase_3, HEAD 258bdb5384ec09ab05d21da78008ccc8f99e48f8.
Verdict: **Recovery C RESOLVED (shutdown)**. Gate 3 remains **INCOMPLETE**: authenticated SQL
readiness was never verified. This review was read-only: no Docker mutation, signal, SQL
connection, restart, backup or cleanup was performed.

## What changed since Recovery C

The [Recovery C assessment](phase3b-recovery-c.md) last observed the Stage C primary running
and could not establish whether the original `docker stop` (SIGINT, `t=-1`) would ever finish.
A fresh read-only `docker inspect` now reports, for container
`e2b6f82f39e85025fafcbf9aac0e84d5543eb4632113d978b610a1fabe3fae50`:

| Field | Value |
| --- | --- |
| StartedAt | 2026-10-29T02:38:42.637929142Z |
| FinishedAt | 2026-10-29T05:58:15.39837182Z |
| Running / ExitCode | false / 0 |
| OOMKilled / RestartCount | false / 0 |
| Config.StopSignal | SIGINT |

The final server's own log (`[1]` is the postmaster, `[163]` the checkpointer) records a clean
fast shutdown with a shutdown checkpoint at `lsn=0/4000028` and
`database system is shut down` at 05:58:15.395 UTC. See the
[log excerpt](../../evidence/phase3b-recovery-c-closure/final-shutdown-log.txt).

## Cause of the shutdown

The host system journal shows a user-requested `systemctl poweroff` at 2026-10-29 05:58:13 UTC.
systemd stopped the Docker daemon, which sent the container's configured stop signal (SIGINT)
to PostgreSQL. That SIGINT, not the Stage C controller's request, produced the clean shutdown.

So the Stage C stop request issued at 02:38:43.187 UTC never stopped the server. A consistent
explanation, **not proven**, is that the signal reached PID 1 while it was still the
entrypoint shell running `initdb`. Linux does not deliver default-action signals to a PID 1
that installs no handler, so the signal was discarded. The daemon then waited indefinitely
because `t=-1` disables SIGKILL escalation. The process tree at signal time was not captured.

## Consequences

- The "outstanding daemon stop" guard in Recovery C no longer protects a running server.
  The daemon that held the wait has since restarted; Docker is now 29.10.1 (was 29.9.2).
- PGDATA in `dbresilience_phase3_pitr_primary_data` was cleanly shut down after initdb.
  The volume has not been modified since. Do not reinitialize it.
- Still **NOT VERIFIED**: system identifier, roles/privileges, lab marker, effective settings,
  authenticated SQL readiness, the 300-second monitor, WAL archiving, BK-01, PITR-01, PITR-02.
- Lesson for Phase 3: never send a stop request during image initialization, and wait for
  the container healthcheck before the first SQL connection.

## Readiness failure: probable root cause

`phase3_bootstrap.py` treats only SQLSTATE `57P03` or the exact text `Connection refused` as
"startup pending". The first attempt ran 78 ms after start, while initdb was still running and
only a Unix-socket temporary server existed. Docker's loopback port publication accepts TCP
connections before the container listens and then closes them. psycopg reports that as an
unexpected connection close, not `Connection refused`. The controller therefore classified a
normal startup state as `bootstrap_authentication_or_transport_failed`. This is a hypothesis:
the original driver message was not retained. Fixing it is the first planned change.

## Secret scan (gitleaks)

[Summary](../../evidence/phase3b-recovery-c-closure/gitleaks-summary.json). gitleaks 8.30.1:

- `gitleaks git . --log-opts=--all`: 19 commits, 5 findings. All were reviewed as false
  positives (three SHA-256 artifact hashes, two prose line breaks). Their fingerprints are
  listed in [.gitleaksignore](../../../.gitleaksignore); a rescan reports no leaks.
- `gitleaks dir .`: every finding outside those three tracked files is in gitignored
  private paths (`.env`, `.local/`). These hold real lab credentials by design and are not
  tracked.
- Cross-check: 13 real credential/marker values from the private files were searched across
  every reachable revision with `git grep` without printing them. There were **0 matches**.
- The GitHub repository is private.

## Validation

Unit suite re-run on 2026-12-05: **1344 passed in 5.54s** (CPython 3.14.10), zero failed or
skipped ([output](../../evidence/phase3b-recovery-c-closure/units.txt)). No integration or runtime
suite was executed. Ruff reports no lint errors.

## Next step (planned, not implemented)

Phase 3 continues with a simplified controller proportional to a local synthetic lab. It keeps
the target-validation guards (labels, project, volumes, empty restore target, no backup
deletion, operator confirmation) and drops the signed-permit/TTY-challenge machinery. See
[the roadmap in the README](../../../README.md#roadmap-to-completion).
