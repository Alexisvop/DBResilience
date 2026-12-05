# Phase 3 runtime preparation evidence

These artifacts qualify read-only preparation, not actual backup/recovery. All real BK-01,
PITR-01, PITR-02, archiving and RPO/RTO remain **NOT VERIFIED**.

- [Complete final unit output](unit-output.txt): 923 passed, zero failed/skipped, 2.85s.
- [Ruff lint](ruff-check.txt) and [Python formatting](ruff-format-python.txt): passed, 62 files.
- [Static configuration](configuration.json) and [rendered model](compose-model.json): no secrets expanded.
- [Final static/preservation checks](static-checks.json): syntax, references, public-path/secret patterns, unchanged historical artifacts and protected resource metadata.
- [Exact recorded commands](commands.json): argv, UTC, exit codes, raw-output SHA-256.
- [Storage observation](capacity.txt), [memory](memory.txt), [device IDs](filesystem-device-ids.txt), [ports](ports.txt) and [local base-image metadata](base-image.txt).
- [CLI refusal](planner-refusal.json) and [entrypoint refusal](entrypoint-refusal.txt): expected exits 2 and 78.
- [Source hashes](sources.sha256), [changed file inventory](files.txt) and [artifact hashes](artifacts.sha256).

Original complete recorded outputs are private under
.local/phase3b-preparation/run-e817ec15e38e42469a12e538913c27b1/, files mode 0600,
run directory 0700. The private recorder and static_checks.py are retained there for local
auditor reproduction. Public copies are reviewed sanitized derivatives; argv hashes in the
ledger refer to original output bytes. Source hashes describe the final source checked here.
Initial repository/source/skill reads occurred before the recorder and have no reconstructed
raw-output artifact. No prompt or conversation transcript is published.

All process supervision and future PostgreSQL identity cases use mocks. Docker inspection
and df/statvfs observations are actual read-only metadata, with no financial database access.
Volume and network inventories and projected protected-container bytes compare equal before
and after. Metadata comparison does not prove financial-row equality.

A broad Ruff format check also inspects Markdown fenced Python and returns 1 for three
unchanged historical captures. That output is retained privately as format-final.txt; historical
records were not reformatted. The passing Python-only format command is the relevant code check.
Initial lint/import/line failures, denied Docker/netlink reads and partial stat failures are
preserved in the private command ledger and not silently counted as passes. The final narrower
checks and approved read-only retries succeeded. No Docker service action was performed.

No image build/pull, resource creation, PostgreSQL/SQL/pgBackRest operation, archive/backup/
restore, credential change, WAL deletion, crash or Git staging/publication was performed.
Runtime remains locked pending independent review, missing worker functionality and explicit
resource-specific authorization. See the [engineering report](../../phase3b-runtime-preparation.md).
