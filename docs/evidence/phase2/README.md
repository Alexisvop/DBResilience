# Phase 2 evidence

`commands/*/command.json` records the actual argv, UTC interval, exit code, private raw-output
hash and public-output hash. Each adjacent `output.txt` is a **sanitized derivative**, not an
unaltered raw capture. Checkout/home paths are replaced by `<PROJECT_ROOT>`/`<HOME>` and known
configured secrets or 16-character prefixes are suppressed. These diagnostic placeholders are
not executable paths. Originals are retained privately under `.local/phase2/commands/` and
excluded from Git. No result, timestamp, synthetic balance or relevant lab identity is changed.
The environment stdin probe is reproduced by the command inventory linked below; its original
argv alone does not contain the stdin program.

`runs/*/` contains generated structured experimental observations, not copied terminal logs.
Each run has `initial.json`, `events.jsonl`, `before.json`, `after.json`, WAL samples,
`result.json`, `summary.md` and `sha256.json`. Crash runs add the exact fault command and
recovery logs/snapshots. The result records status, commit and executed-source hashes, identities,
settings, seed, UUIDs, classifications and limitations. Source hashes are authoritative for
uncommitted code used in each run; an older Git HEAD alone does not identify that code.

Each `sha256.json` checks all artifacts in its run except itself. `public-files.sha256`
checks the historical 334-entry initial Phase 2 snapshot published at
`e5bd1d8761d94fc5ab32dd6fd7f03bcc5a93a8a8`. It is distinct from preserved Phase 1 lists
and the [historical closure manifest](../phase2-runtime-closure/README.md). The
[audit-remediation manifest](../phase2-audit-remediation/README.md) covers the current selection.
Do not compare old manifests against newer source versions and call version changes corruption.

Use the [report](../../phase2-report.md) for result interpretation and
[command inventory](commands.md) for exact execution. Failed lint attempts and the refused
WAL attempt during normal restart are retained. Skips and refused executions are not passes.
Historical Phase 1 captures and all 40 privacy derivatives remain unchanged.
