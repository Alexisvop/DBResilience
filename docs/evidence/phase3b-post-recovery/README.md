# Post-recovery Gate 3 preparation evidence

Read the [technical report](../../phase3b-post-recovery-bootstrap.md). This qualification
contains synthetic tests and read-only native discovery only. No new execution grant,
versioned permit, reservation, container, PGDATA or PostgreSQL process was created.
Recovery B remains confirmed; its original signed records and prior evidence are preserved.

The complete safe unit suite passed 1319 tests in 6.21s, zero failed/skipped; focused tests
passed 293 in 3.15s. New transition cases: 51. Failed fixture/reader/lint attempts remain
separate private evidence and are not counted as passing runs. Public records contain no
secrets, approval challenges, HMAC material, private host paths or raw daemon diagnostics.

Current plan and command outcomes are preparation evidence, never execution authority.
Actual bootstrap, SQL verification, WAL archiving, backup/restore/PITR and RPO/RTO remain
NOT RUN / NOT VERIFIED. Original HOLD/expired permit are unchanged. A new independent
authorization and fresh interactive grant are required before any container creation/start.

- [Sanitized current plan result](result.json)
- [Complete safe unit output](units.txt)
- [Static/privacy/preservation checks](checks.json)
- [Command outcomes, including retained failures](commands.json)
- [Source hashes](sources.sha256)
- [Public artifact hashes](artifacts.sha256)
