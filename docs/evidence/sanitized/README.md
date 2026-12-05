# Sanitized historical evidence and provenance

Files in this directory are **derived historical artifacts, not unmodified raw execution
output**. The retained input of every derivative is copied byte-for-byte under
`.local/privacy-review/original-tree/`. Existing local input paths are also retained unchanged
and explicitly ignored; none was deleted. The input may already have credential redactions
from earlier sessions, especially the first integration failure and rendered configuration.
This review does not claim to recover pre-redaction credentials or diagnostics.

`provenance.json` maps each original path and source SHA-256 to its separately named public
copy, derivative SHA-256, reason, format and transformation counts. Text/Markdown derivatives
also carry an explicit notice. JSON/JSONL are identified by this directory and catalog so
their data formats remain parseable. `derivatives.sha256` checks the 40 public derivatives.

## Changes made

- The identifying checkout prefix is replaced by `.`. Captured argv and cwd values are now
  relative to the documented project-root working directory and remain usable there.
- Other personal home/cache paths become `<USER_HOME>` diagnostic placeholders.
- Names of unrelated containers, images, volumes and networks use stable anonymous labels.
- Non-lab localhost port numbers use stable `<OTHER_LOCAL_PORT_NN>` placeholders. PostgreSQL
  ports 5432/55432/55433 and all DBResilience resource names remain unchanged.
- Public command-registry output references select either a sanitized derivative or an
  unchanged public artifact through a correct relative path. Their original values remain
  in the private input registry. Two otherwise unflagged registries also needed derivatives.
- The combined terminal capture originally named `original-after.json` is published as
  `fresh-phase1-20261024/original-after.txt`; its input was not a pure JSON document.

No status, test count, timestamp, version, lab identifier, synthetic financial value or
reported failure was changed. Sanitization is not a new test execution. Synthetic UUIDs,
ledger values, cluster/container identities and relevant PostgreSQL configuration are retained.
Embedded historical probe code remains documentary data; production source, scripts and SQL
were not edited by this review. Any failed/omitted/simulated scenario keeps that meaning.

## Historical manifests and Phase 1 closure snapshot

The original three `deliverable-sha256.txt` files remain unchanged as historical records:

| Period | Public historical record | Intended private snapshot | Verified files |
| --- | --- | --- | ---: |
| Initial implementation | [manifest](../deliverable-sha256.txt) | `.local/privacy-review/historical/initial/` | 55 |
| Corrections | [manifest](../corrections/deliverable-sha256.txt) | `.local/privacy-review/historical/corrective/` | 82 |
| Fresh bootstrap | [manifest](../fresh-phase1-20261024/deliverable-sha256.txt) | `.local/privacy-review/historical/fresh/` | 148 |

Every historical entry was verified against its matching archived file, including earlier
source versions. They are not checksums of the current release tree. Some entries intentionally
refer to private historical captures or superseded versions; those archives are not part of
the public tree. Their record hashes and validation scope are in
[historical-manifest-verification.json](historical-manifest-verification.json). Do not run an
old historical manifest against the current checkout and interpret version differences as
corruption. The copied `manifest.sha256` can be checked with its intended private snapshot
as the working directory. A public clone can inspect the records but lacks those private trees.

The immutable `current-files.sha256` is now the **Phase 1 documentation-cleanup snapshot**
from commit `a390c8da9a31dd3f1871b637493d6f59d1545195`: 155 checksum entries covering the
156-file tree except the manifest itself. Its historical filename is retained. Check it
against that commit in a separate checkout, not against subsequent Phase 2 implementation.
The original 157-file [selection](proposed-files.txt) likewise remains historical; the initial
commit added [.gitattributes](../../../.gitattributes) for 158 paths, before documentation cleanup.
No historical checksum list or capture was rewritten for Phase 2.

The 40 derivatives remain unchanged and can still be verified in the current checkout:

```bash
sha256sum --check docs/evidence/sanitized/derivatives.sha256
```

Phase 2 current-file hashes and new capture provenance are described in
[Phase 2 evidence](../phase2/README.md). Private originals, configuration, archives,
environments and caches remain excluded.

[validation.json](validation.json) records the historical privacy-review checkpoint.
It is not a fresh validation of subsequently edited documents. Later changes are recorded
in the [engineering log](../../engineering-log.md). The provenance catalog retains all 40
capture transformations, their source/derivative hashes and individual technical reasons.

## Evidence-retention decisions

All six byte-identical groups were retained. Equal bytes do not replace experiment identity
or command/exit-code context; no evidence was consolidated or deleted.

| Group | Artifacts (paths relative to `docs/evidence/`) | Reason |
| --- | --- | --- |
| Lint | `corrections/lint-final.txt`, `corrections/lint-initial.txt`, `fresh-phase1-20261024/lint-corrected.txt`, `fresh-phase1-20261024/lint-initial.txt`, `fresh-phase1-20261024/lint-last.txt`, `fresh-phase1-20261024/lint-post-record.txt` | Preserve six command/run attributions. Consolidation has negligible size benefit and would need reference updates. |
| Empty output | `corrections/shell-check.txt`, `fresh-phase1-20261024/bootstrap/project-before.txt`, `fresh-phase1-20261024/shell-check.txt` | Shell syntax success and absence of project resources are different observations. |
| Restart snapshot | `fresh-phase1-20261024/bootstrap/after-restart.json`, `fresh-phase1-20261024/bootstrap/before-restart.json` | Exact equality is the persistence observation. |
| Integrity | `fresh-phase1-20261024/bootstrap/integrity.txt`, `integrity-final.json` | Same expected invariants from separate execution periods. |
| Original preservation | `fresh-phase1-20261024/bootstrap/original-after.json`, `fresh-phase1-20261024/bootstrap/original-before.json`, `fresh-phase1-20261024/reuse-refusal/original-before.json` | Retain protected-original comparisons across bootstrap, restart and refused reuse. |
| Formatting | `fresh-phase1-20261024/format-check.txt`, `fresh-phase1-20261024/format-last.txt`, `fresh-phase1-20261024/format-post-record.txt` | Preserve three command/run attributions; consolidation would need reference updates. |

Dated reports, command inventories and patch files retain their historical observations.
The inventories contain shell commands and verification probes, not conversational transcripts.
References to the local original requirements file, old file lists or execution-tool versions
are historical observations. Some inventory/checksum probes require the retained private
snapshot and are not fresh-clone setup instructions; use the README and current manifest.
Current repository boundaries are described in [security and safety](../../security-and-safety.md).
Future captures require privacy review; the runtime validator does not automatically sanitize
new outputs. New evidence measurements must be recorded separately from documentation edits.
