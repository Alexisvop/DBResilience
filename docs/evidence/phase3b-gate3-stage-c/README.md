# Stage C failed operational attempt

Verdict: **BLOCKED**. One authorized create/start and real PostgreSQL initialization occurred;
authenticated readiness failed, cleanup returned UNKNOWN, and read-only inspection showed
the owned primary still RUNNING. See the [report](../../phase3b-gate3-stage-c-report.md).

Public evidence excludes secrets, TTY challenges/responses, HMAC material and private host
paths. Complete operational records, process/native snapshots and new/original controls remain
private under .local/. No production-source change or automatic retry was performed.
The historical 1319-pass unit run is not repeated or counted as live Gate 3 acceptance.

- [Operational result and blockers](result.json)
- [Recorded UTC event sequence](timeline.json)
- [Static/privacy/preservation checks](checks.json)
- [Command outcomes, including failed diagnostics](commands.json)
- [Unchanged production source hashes](sources.sha256)
- [Public artifact hashes](artifacts.sha256)
