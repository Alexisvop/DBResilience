# Recovery B reboot reconciliation evidence

This directory contains sanitized qualification evidence for the
[reboot correction](../../phase3b-recovery-b-reboot.md). Native inventories, host journal,
authorization fingerprints and full operational diagnostics remain private under .local/.
Historical evidence directories are unchanged. No Docker mutation or PostgreSQL operation
is part of this qualification; synthetic execution tests are not real retirement evidence.

Complete unit result: 1268 passed in 5.85s, zero failed/skipped. Focused recovery/reconciliation:
110 passed in 0.65s. Ruff lint and code format pass. The broad repository-format diagnostic
for three pre-existing historical Markdown files is retained privately and reported separately.

Command registries retain exit codes, timings and hashes, with private run paths replaced by
placeholders. Source and artifact SHA-256 manifests support independent local verification.
No plan hash, receipt or successful dry-run authorizes execution or PostgreSQL bootstrap.

- [Sanitized dry-run and preservation result](result.json)
- [Complete unit output](units.txt)
- [Static and privacy checks](checks.json)
- [Executed command registry](commands.json)
- [Source SHA-256 manifest](sources.sha256)
- [Public artifact SHA-256 manifest](artifacts.sha256)
