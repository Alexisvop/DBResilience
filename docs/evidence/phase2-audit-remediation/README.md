# Phase 2 pre-PR audit remediation evidence

Scope: AUD-01 through AUD-05, starting from `Fase_2` at
`3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`. Protected Phase 1 baseline:
`a390c8da9a31dd3f1871b637493d6f59d1545195`. No commit or publication is performed by these checks.
See the [correction record](../../phase2-audit-remediation.md).

- [unit-output.txt](unit-output.txt): final complete safe-unit stdout, sanitized for known
  credentials and private/personal paths. Counts and timing retain their actual meaning.
- [checks.json](checks.json): command results, unit/JUnit counts, source hashes, provenance,
  static validation and immutable-evidence verification. Raw command records, intermediate
  lint/format failures, JUnit and originals remain private under ignored
  `.local/phase2-audit-remediation/`; none belongs to the publication selection.
- [proposed-files.txt](proposed-files.txt): exact reviewed remediation paths for a later Git
  authorization, including this evidence. It is not a staging action.
- `public-files.sha256`: current selected public tree, excluding only this manifest itself.
  The existing 334-, 390- and 399-entry Phase 2 manifests remain byte-identical historical
  snapshots at e5bd1d8, 33c82f4 and 3808f78 respectively.

No live PostgreSQL, Docker command, runtime harness, server/client signal experiment,
integration reset, resource lifecycle operation or Phase 3 implementation ran. New regression
cases use mocked authorization/Git and synthetic temporary files. Existing finite helper
and driver unit doubles are not live reliability experiments.

## Canonical current manifest selection

Start with all 400 tracked paths from the approved remediation baseline. Add only the
explicitly reviewed new public paths listed in proposed-files.txt. Exclude the new current
manifest from its own entries. Sort unique repository-relative POSIX paths lexicographically;
hash each file's exact bytes with SHA-256 and write `digest`, two spaces, path and LF per entry.
Do not discover every untracked file or include ignored/private files. In particular, the
pre-existing local session transcript is not selected. Earlier manifests and captured bytes
must never be regenerated or normalized. After publication, the same selection is the
tracked public tree excluding this manifest.

From the project root, read-only verification:

```bash
sha256sum --check docs/evidence/phase2-audit-remediation/public-files.sha256
sha256sum --check docs/evidence/sanitized/derivatives.sha256
git diff --check main...Fase_2
git diff --check main
```

The latter also checks pending tracked changes while remediations are uncommitted. Neither
Git command inspects new untracked files; the static validation separately checks all new
public text. Worktree .gitattributes supplies exact-path/category evidence exceptions, which
must be included in the future reviewed commit for the same policy in another checkout.

Safe unit reproduction requires a newly selected empty temporary directory and explicit
authorization for test artifacts. The recorded command uses tests/unit only, disables the
cache provider and all four destructive opt-ins, and keeps JUnit/temporary data private.
Private command-path placeholders in checks.json are documentary, not runnable argv.

These results do not qualify sustained load during failure, current corrected crash recovery
or fresh corrected bootstrap. All three remain NOT VERIFIED and require separate review and
execution authorization. Hashes establish byte consistency, not independent machine identity.
