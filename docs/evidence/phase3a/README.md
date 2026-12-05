# Phase 3A safe validation evidence

These are local stage 3A implementation checks, **not backup/restore/PITR execution evidence**.
The [engineering report](../../phase3a-report.md) defines scope and limitations.

- [Complete unit output](unit-output.txt): 593 passed; includes all Phase 3 cases.
- [Phase 3 verbose subset](phase3-unit-output.txt): 180 cases, not additional to 593.
- [Ruff check](ruff-check.txt) and [format check](ruff-format.txt).
- [Compose static output](compose-static.txt): intentionally empty output, successful exit 0.
- [Backup planner](planner-full.json) and [expected execution refusal](planner-refusal.json).
- [Command ledger](commands.json): exact argument arrays, UTC timestamps, exit codes and raw/output hashes.
- [Final static/security checks](checks.json).
- [Actual new/modified files](files.txt).

The public text captures are complete sanitized derivatives of the selected private output
files, not raw terminal copies. Absolute project/home prefixes become documented placeholders
through the existing redactor. The command ledger identifies raw/public hashes and private
relative capture directories. It retains unsuccessful/intermediate checks, including initial
Ruff failures and an early local-link check before evidence files existed. No prior Phase 1/2
evidence is rewritten. Empty outputs remain zero bytes. No credentials or private Docker
inspect captures are copied here. No Phase 3 secret was generated.

The first inspection and baseline synchronization preceded the private recorder. Those
tool-session commands included pwd, rev-parse/status/diff/branch/remote, ls-files, ls-remote
(sandbox network denial), fetch --no-tags origin main (approved retry), merge-base --is-ancestor,
show, switch --no-track -c Fase_3 followed by the verified SHA (first denied, approved retry
succeeded), SHA-256 of PROJECT_SPEC.md, cat/sed/rg of requirements/source/reports, OS/kernel,
shell/version/disk/RAM/resource inventory and official-source web queries. Their conversation
tool outputs are the original record; no retrospective command timestamps, per-subcommand
exit codes or raw-capture files are invented. Their findings are in the report and private
baseline.json. The command ledger covers subsequent recorded commands, not every file read
or editing operation in the session. Local evidence-export scripts also performed no SQL,
resource mutation or publication. One initial export attempt failed on a missing redactor
argument and was corrected before producing derivatives.
An initial metadata-comparison helper also saw its own not-yet-finalized recorder directory;
it was corrected to select completed records. An empty successful Compose capture initially
triggered the new-file newline check; empty files are now accepted without altering captures.

Recorded inspection used only Docker ps/version/image inspect/volume ls/network ls and selected
container inspect fields. No container environment or secret DSN was printed. The approved
inventory source remains private under .local/phase3/inventory.py. Full initial/final inventories
and protected metadata comparison remain private; public checks contain only their outcome.
The static check source is retained privately as .local/phase3/static_checks.py and its hash
is in checks.json. It checks syntax, JSON/JSONL, local Markdown link paths, new public host-path
and whitespace policy and byte equality of existing implementation against the merged SHA.
It checks heading fragments in changed Markdown, but does not resolve remote links. External documentation URLs were
consulted separately. Negative unit cases are simulations, with no real WAL deletion or corruption.
