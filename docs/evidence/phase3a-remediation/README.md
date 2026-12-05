# Phase 3A remediation evidence

Scope: A3-01 through A3-05; see the [engineering report](../../phase3a-remediation.md).
These artifacts establish safe unit/static checks, not a real backup, archive or restore.
Runtime is BLOCKED. All credential fixtures are synthetic; private credentials are not read.

- [Complete corrected suite](unit-output.txt): 689 passed, including 96 new regressions.
- [Initial focused run](regressions-initial.txt): 96 passed before the full run; not additional
  tests. Two valid-fixture display IDs were subsequently shortened; the full run uses final code.
- [Ruff lint](ruff-check.txt), [format check](ruff-format.txt), [static checks](static-checks.json).
- [Planner](planner.json), [CLI execution refusal](planner-refusal.json),
  [entrypoint execution refusal](entrypoint-refusal.txt).
- [Protected resource preservation](preservation.json), [check/provenance data](checks.json).
- [Recorded argument arrays, UTC and exit codes](commands.json), [changed files](files.txt),
  [source checksums](sources.sha256).

Complete raw command output remains under ignored .local/phase3-remediation/run-*/. Public
captures are complete sanitized derivatives: project/home paths become placeholders through
the existing redactor. Raw/public hashes identify each derivative. This ledger records
validation/inspection commands after recorder setup, not every file read or editing operation.
Initial Git checks and source/specification reads retain their original conversation output;
no retrospective timestamps or per-subcommand exit codes are invented.
Intermediate Markdown checks ran before all referenced capture files existed and reported
those missing paths. Complete raw failures remain private; the final static artifact is a
separate successful check after the evidence files were present.

The initial sandbox Docker inventory failed; the authorized read-only retry succeeded.
No daemon restart, service configuration, host permission or group change was performed.
Source-only import ordering and formatting were corrected before tests. No original Phase 3A
or Phase 1/2 evidence is overwritten. A pre-existing untracked local artifact is excluded from
the deliverable inventory and checked for preservation without publishing its contents.

Private static-check source and hash are retained with the raw records. Checks cover Python
syntax, JSON/JSONL, local Markdown links and changed-heading fragments, changed-text exposure/
whitespace patterns, unchanged historical evidence/implementation and the unit-isolation AST.
The exposure scan uses patterns, not real secret values; it is not comprehensive secret
discovery. No .env/private credential file is opened for that scan.
