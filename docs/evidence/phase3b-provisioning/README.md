# Phase 3B provisioning preparation evidence

These artifacts qualify safe preparation before Gate 2. They do not grant execution permission
or prove provisioning, PostgreSQL bootstrap, archive durability, physical backup or restore.
See the [technical report](../../phase3b-provisioning.md).

| Artifact | Meaning |
| --- | --- |
| [unit-output.txt](unit-output.txt) | New complete safe run: 1009 passed, zero failed/skipped, 2.66s |
| [admission.json](admission.json) | Native read-only identity/capacity/preservation observations |
| [checks.json](checks.json) | Current static, syntax, privacy, historical preservation and Git checks |
| [commands.json](commands.json) | Sanitized command templates, actual exit codes/durations; private paths replaced |
| [artifacts.sha256](artifacts.sha256) | SHA-256 of this evidence snapshot |

Private records under ignored `.local/phase3b-final/` retain complete command output, initial
source hashes, native metadata/IDs, intermediate failures, static Compose models and dry-run
plans. No real private credential file was read. New private credentials do not yet exist.
The real read-only discovery and default CLI dry-run passed; all mutation tests used mocks
or temporary files. Initial failed checks remain separate from successful final runs.

The Docker service was already active. Three protected containers stayed exited, four existing
volumes including Oracle, seven networks and five image identities matched Gate 1. This is
metadata evidence, not a newly queried SQL comparison. No containers/volumes/networks were
created, no image built/pulled and no PostgreSQL/pgBackRest operation ran. Original startup
and planner execution locks remain active. Phase 3B acceptance is pending real authorized
bootstrap, backup **and independent restore**; PITR-01/PITR-02 are NOT RUN.
