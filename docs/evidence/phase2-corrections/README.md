# Phase 2 corrective validation evidence

Date: 2026-10-25 UTC. Baseline: `Fase_2` at
`e5bd1d8761d94fc5ab32dd6fd7f03bcc5a93a8a8`.

This directory records isolated corrective validation, not new PostgreSQL experiments.
No Docker or PostgreSQL action was executed. The final unit output is 320 passed; historical
integration/crash results are not validation of the corrected runtime.

- [Command inventory](commands.md): actual commands, intervals, exit codes and output links.
- [Initial static probe](validation-first.json): retained failure because the validation
  target had not yet been written; this is not a runtime test failure.
- [Validation](validation.json): preservation, provenance, privacy, links and Git inspection.
- [Changed paths](changed-files.txt): exact modified/new files, including this evidence.
- `public-files.sha256`: historical 390-entry corrective snapshot published at
  `33c82f4abbbac6bd5bffe10b40fa65adfaf3ed76`, excluding itself. It remains unchanged;
  the [closure manifest](../phase2-runtime-closure/README.md) preserves the later 3808f78 snapshot.
  The [audit-remediation manifest](../phase2-audit-remediation/README.md) covers the current selection.

Each command output is a **sanitized derivative**, not unaltered raw execution output.
Schema-version-2 metadata redacts structured argv values and records redaction reasons/indices.
Personal checkout/home paths become `<PROJECT_ROOT>`/`<HOME>`; known credentials, DSNs and private
paths are suppressed. Redaction placeholders are documentary, not executable arguments.
All statuses, counts, intervals, exit codes and relevant failure diagnostics remain meaningful.
Private exact argv and raw output are retained under ignored `.local/phase2/commands/`, mode
0600, with raw/public SHA-256 links in the metadata. The final basetemp argument is redacted
publicly; its safe project-relative form is `--basetemp=.local/phase2-corrections/pytest-deadline-complete`.

Failed attempts are retained and must not be added to the final test count. The denied local
socket operation is a sandbox limitation; successful final IPC tests use in-memory fakes.
No historical run, pytest output, command record or privacy derivative was rewritten.

Preservation validation compares the locally retained 335-path pre-edit baseline to current
protected files. Old manifest hashes are compared to that baseline, not to edited source.
Private provenance checks require retained local originals and cannot be reproduced from a
public clone alone. The old manifest was verified against its recorded Git revision during
closure. Current public hashes can be verified from the project root:

```bash
sha256sum --check docs/evidence/phase2-audit-remediation/public-files.sha256
sha256sum --check docs/evidence/sanitized/derivatives.sha256
```

The isolated tests contain explicitly synthetic passwords, DSNs and `/home/synthetic` or
`/home/person` paths to prove redaction. These are test inputs, not real identity metadata.
See the [corrective report](../../phase2-corrective-report.md) for limits and acceptance.

Four failed-test output derivatives preserve 32 trailing-whitespace lines emitted by pytest.
At the corrective checkpoint these captures were untracked and outside the tracked diff check.
They were subsequently committed. AUD-05 adds exact-path/category whitespace exceptions while
preserving every byte; see [audit remediation](../../phase2-audit-remediation.md). The original
filenames/counts and checkpoint validation.json remain unchanged.
