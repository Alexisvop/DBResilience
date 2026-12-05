# Phase 3 PITR infrastructure evidence (Milestone 1)

Run on 2026-12-05 UTC from `a0c85c8` plus the Milestone 1 changes. See
[backup and PITR](../../backup-and-pitr.md). Operator-authorized steps: build, start, read-only
SQL verification, clean stop. No stanza, backup, restore or PITR was run.

- [Run summary: image, timings, created resources](run.json)
- [Read-only SQL verification](sql-verify.json): lab marker through the Phase 1 connector,
  refused DDL for the application role, settings, roles, cluster identifier and archiver counters
- [Native container/volume validation](native-validation.txt) with `backup_safety` validators
- [Primary log excerpt](primary-log-excerpt.txt): startup, visible archive failures, clean shutdown

The archive failures (pgBackRest exit 103, "has a stanza-create been performed?") are
expected before `stanza-create`. PostgreSQL retained the WAL and counted the failures in
`pg_stat_archiver`. No credential is included; the private environment file is
`.local/pitr/.env` (gitignored, mode 0600).
