# Documentation and publication privacy review

> **Update 2026-12-05:** superseded by the [Recovery C closure](archive/phase3/phase3b-recovery-c-closure.md).
> The primary shut down cleanly (exit 0) on 2026-10-29 05:58 UTC during a host poweroff,
> when the Docker daemon sent SIGINT. The "still running" observations below are historical.

Review date: 2026-10-29 UTC. Baseline: Fase_3,
`cdf64e37b8fead6f00379961b079d9b3afb9d5f6`, equal to the local origin/Fase_3 reference.
The initial working tree and index were clean. No remote fetch or publication occurred.
Scope: documentation corrections and static inspection of the local tree and Git history.
No Docker/PostgreSQL inspection, SQL, signal, experiment or credential rotation was performed.

## Technical presentation

The [README](../README.md), [architecture](architecture.md), [Phase 3 design](phase3-architecture.md),
[security](security-and-safety.md), [limitations](limitations.md) and [testing](testing.md)
now distinguish implemented Phases 1/2, prepared Phase 3A and incomplete Phase 3B.
The Phase 2 corrected crash runtime, sustained load at failure and fresh corrected bootstrap
remain unverified. Historical bounded crash/client results are not production HA evidence.

The latest [Stage C report](archive/phase3/phase3b-gate3-stage-c-report.md) proves PostgreSQL 18.6 initialization
and startup through logs, followed by failed authenticated SQL readiness and UNKNOWN final
shutdown. [Recovery C](archive/phase3/phase3b-recovery-c.md) subsequently observed the new primary still running.
That is the last recorded observation, not a fresh runtime claim. Its network correction does
not resolve SQL readiness or the outstanding daemon stop. Gate 3 remains BLOCKED. Real WAL
archiving, BK-01 backup/restore, PITR and observed recovery RPO/RTO remain NOT VERIFIED.

Earlier preparation summaries are explicitly historical. Valid failed results, timings, hashes,
receipts and raw/public evidence are preserved. No source, SQL, infrastructure, master
specification, existing evidence artifact or historical manifest was changed. Editorial review
terminology in three reports changed without altering their measurements or acceptance status.

## Tree and history inspection

The initial complete tracked selection contained **624 files**, including **483 evidence files**.
All **19 locally reachable commits** were inspected, covering **708 distinct file blobs**
(**5137945 bytes**), plus commit metadata. No ignored private configuration path was found in
those Git trees. The audit checks the pending documentation additions as well as tracked files.

Scanning compared 13 distinct existing local secret/marker values and their 16-character
prefixes without printing them. Additional checks covered private-key/certificate markers,
common provider-token formats, credential assignments/URLs, mixed-token entropy, personal
paths/emails, conversation markers, session filenames and AI references. No real credential,
private key or private certificate was identified in the inspected tree or reachable revisions.
This is a scoped negative finding, not proof of universal secret absence or past rotation.

Candidate matches were reviewed: generated-value placeholders, synthetic test passwords/DSNs,
redaction regexes, source hashes, package maintainer metadata and a public GPG signature ID
are not live secrets. Current /home/synthetic and /home/person references are labeled attack
fixtures, not personal host paths. No actual personal home path was identified in HEAD.

## Historical publication findings

| Finding | Location and revision | Required disposition |
| --- | --- | --- |
| Session transcript with personal workspace paths | `codex-session-01a17655-1a77-7a52-b9b3-6af7db4cec92.md` in `d3f18798c088ae05c5426bd6741b45b61e1b8d78`; absent from HEAD | Review historical exposure and repository visibility before publication. Preserve the original privately. Any history rewrite or separate sanitized publication requires explicit authorization. |
| Original conversational requirements and personal background | `PROJECT_SPEC.md` in `0aedb1d434a8baf758afb3ae978f1eb03b1b8128`; absent from HEAD | Use the existing public technical specification; review historical privacy independently. Ignoring a file does not remove committed contents. |
| Superseded workflow/AI-review material | `docs/first-commit-review.md` and `docs/phase1-report.md` in `0aedb1d434a8baf758afb3ae978f1eb03b1b8128`; absent from HEAD | Include these paths in any separately authorized historical publication review; do not discard valid engineering evidence. |
| Author identity metadata | Author/committer email matches in all 19 inspected commit objects | Confirm the operator's intended public attribution. No personal values are reproduced here. |

The transcript revision is reachable through local Fase_2 and origin/Fase_2 references; it is
not an ancestor of the current Fase_3 HEAD. These observations establish local reachability,
not the current server visibility, external clones or exposure to third parties. No remote service was contacted. No confirmed historical
secret was found, so no specific compromised credential is named. If independent review later
confirms a secret, revoke/rotate it before separately approved history remediation; history
rewriting alone cannot invalidate credentials or copies already obtained.

## AI references and evidence retention

Conversational review wording was replaced with independent technical review in
[Phase 3A remediation](archive/phase3/phase3a-remediation.md), [Phase 3A report](archive/phase3/phase3a-report.md) and the
[Gate 1 report](archive/phase3/phase3b-gate1-report.md). The historical review requirement remains intact.
No session transcript or complete prompt was identified in the current tracked tree.

Codex version observations in historical environment evidence, tool names in inventory
commands, excluded private directories and descriptions of previous sanitization remain.
They describe reproducibility or security boundaries and are not conversational instructions.
Historical captures and checksum manifests retain their original bytes; their snapshot hashes
are not silently regenerated against edited documentation. The new
[documentation checksum selection](evidence/documentation-review/files.sha256) covers this revision.

## Validation and remaining publication decision

Static results and command exit codes are recorded in
[checks.json](evidence/documentation-review/checks.json). All repository Markdown relative
link targets and supported anchors were checked; external URLs were not contacted. Fenced
terminal captures and inline code are excluded from link parsing. Ruff, syntax, JSON/JSONL,
dependency consistency, scoped privacy and Git whitespace checks cover this checkout.
The full unit suite was not rerun for documentation-only edits. The prior 1344 passes remain
historical source qualification and are not claimed as new tests or runtime acceptance.

Private full scan findings, command output, baseline hashes and provenance remain under
ignored .local/ with restrictive permissions. Public findings contain no secret values,
private host paths or raw authentication records. No files were staged or committed.

Documentation now presents the incomplete laboratory accurately. The publication verdict is
**REQUIRES CORRECTIONS** until the operator independently resolves the historical transcript,
conversational/personal material and attribution decision. No automatic history rewrite,
cleanup or change in repository visibility is justified. Recovery C also remains an explicit
operational blocker; this review does not resolve it or authorize another signal.
