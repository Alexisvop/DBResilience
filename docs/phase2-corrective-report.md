# Phase 2 corrective engineering report

Date: 2026-10-25 UTC.
Scope: the seven Phase 2 audit findings. Baseline branch: `Fase_2`, commit
`e5bd1d8761d94fc5ab32dd6fd7f03bcc5a93a8a8`, initially clean and equal to `origin/Fase_2`.
Protected `main`: `a390c8da9a31dd3f1871b637493d6f59d1545195`.
No branch switch, staging, commit, push, merge or infrastructure action was performed.

## Result and verification boundary

All seven code findings are **FIXED**, with isolated regression evidence. The final safe unit
suite passed **320 cases in 1.68s**, zero failures, warnings or skips. It contains the previous
151 cases and 169 new cases. [Complete actual output](evidence/phase2-corrections/commands/unit-deadline-complete-fce73f29-0e27-4b25-b0f8-6b88b3b0d695/output.txt).
Ruff [passed](evidence/phase2-corrections/commands/lint-closure-30021367-a63d-487b-8045-a7fceb5f0340/output.txt), format validation reported
[43 files already formatted](evidence/phase2-corrections/commands/format-closure-d55ccf3c-02ed-45a2-9e88-c18a94d82440/output.txt), and shell syntax
[passed](evidence/phase2-corrections/commands/shell-final-265a3c39-624e-4011-9a6a-1f9a5f236e45/output.txt). The configured-secret scanner
[found no current secret or 16-character prefix](evidence/phase2-corrections/commands/secrets-verified-1d0ff72c-ba5e-424d-9bcb-e444d3bc557a/output.txt); this is a
scoped check, not a universal secret detector.

These results validate corrective code paths with mocks, deterministic clocks and synthetic
filesystem states. They do not constitute a new PostgreSQL bootstrap or crash/recovery run.
The 42 database regressions, three WAL/client cases and four destructive cases are **NOT RUN**
against the corrected runtime. Full updated Phase 2 runtime acceptance remains pending external
review and separately authorized integration. Historical experimental bytes remain unchanged.

## Finding resolution

| Finding | Original cause | Correction and files | Isolated proof | Status |
| --- | --- | --- | --- | --- |
| H-01 | Unknown names fell through to a fault branch with hardcoded execution | `experiments.py` validates an allowlist before resource access; every destructive branch requires an explicit boolean and both target IDs | Unknown/malformed names, false or malformed authorization, missing/wrong IDs; mutation/evidence/injector spies must remain unused | FIXED |
| H-02 | Only selected Compose fields were checked before startup | `compose_validation.py` validates the complete rendered model; `bootstrap_phase2.py` starts that snapshot through stdin | Extra/public ports, mounts/socket/protected PGDATA, wrong roles/auth/image/labels/network, host namespaces, devices/capabilities and unknown fields; startup spy remains unused | FIXED |
| M-01 | Result was published before summary/hashes; failure attempted to overwrite it | `experiment_evidence.py` prepares/verifies artifacts and publishes result last with exclusive atomic links; `experiments.py` preserves execution errors and finalizes after cleanup | Summary/hash/result failure, partial data, existing files, repeated attempts, original error preservation and post-publication cleanup diagnostic | FIXED |
| M-02 | Predicate/child/subprocess waits could overrun or implicitly join forever | `execution.py`, `owned_clients.py`, `experiment_client.py`, `experiments.py`; scoped adapter in `database.py`, budgets in `crash_safety.py`/`wal.py` | Late predicates/driver ACK, remaining subprocess budgets, Docker timeout, partial IPC, stuck/unkillable owned children, ownership changes, repeated cleanup and inconclusive reporting | FIXED |
| M-03 | Client classification, supervisor ACK knowledge and final SQL effect were mixed | `experiments.py` adds separate observer fields in new schema-version-2 records | Valid and contradictory outcome combinations; original UUID preserved; ACK evidence cannot be labeled unknown to its observer | FIXED |
| L-01 | Raw argv was public | `redaction.py` and `record_phase2_command.py` redact structured options, assignments, DSNs, headers/tokens and private paths; raw argv stays private | Synthetic passwords/options, URL/libpq DSNs, headers, assignments and paths; harmless Python echo confirms public output/metadata redaction | FIXED |
| L-02 | Path creation preceded complete parent validation | `private_paths.py` and `bootstrap_phase2.py` use owned descriptors, no-follow traversal and exclusive private file creation | Symlinked/replaced parents, wrong permissions/ownership, malformed components and existing/symlink files in temporary directories | FIXED |

All source paths in the table are under `src/dbresilience/` except the two named scripts in
`scripts/`. Detailed contract and incomplete-run handling are in
[WAL/crash recovery](wal-and-crash-recovery.md#corrective-execution-contract).

## Important implementation decisions

- The scenario allowlist is checked inside the imported execution function, independently of
  argparse. Unknown identifiers fail before target inspection, SQL, evidence or fault injection.
- Compose comparison uses an explicit full model and only known inert renderer defaults.
  Secrets are compared in memory; error messages never include their values. `--file -`
  prevents startup from rereading a subsequently changed source configuration.
- Application-level monotonic budgets propagate into Docker, native psycopg waits, JSON IPC
  and owned-process waits. Git metadata commands also use remaining budgets; timed-out
  command cleanup has a separate two-second cap without an unbounded pipe drain. Nested
  scopes never extend a parent operation. Cleanup has its own
  five-second budget, and publication has a separate bounded preparation period.
- Client subprocesses use explicit `Popen` ownership checks and bounded waits. This avoids an
  implicit multiprocessing interpreter-exit join. Only processes launched by this supervisor
  can receive cleanup signals. No actual cleanup signal was sent during unit verification.
- Only explicit Phase 2 deadline scopes select the bounded database connector. The original
  Phase 1 connector settings, transfer implementation and financial SQL remain unchanged.
  A timed-out COMMIT wait remains a driver error/unknown result with its original UUID.
- Summary and hash publication precede the atomic final result. A pre-publication error leaves
  an incomplete run; original execution exceptions are retained. A cleanup error after an
  already valid final publication preserves that result and explicitly requires manifest review.
- New records separate client outcome, supervisor state, sent-COMMIT observation, driver ACK
  and reconciled SQL effect. Unobserved wire delivery uses null. CR-03 observes ACK before
  client exit; real server-to-driver ACK loss remains unproven.
- Private argv/raw output remain mode 0600. Public metadata contains redaction reasons/indices
  and safe derivatives. Existing historical records are not rewritten.

## Safe test coverage

| New test file | Cases | Main findings |
| --- | ---: | --- |
| `tests/unit/test_phase2_authorization_bootstrap.py` | 76 | H-01, H-02 |
| `tests/unit/test_phase2_finalization.py` | 18 | M-01 and CLI publication outcomes |
| `tests/unit/test_phase2_deadlines.py` | 26 | M-02 and preserved Phase 1 connector selection |
| `tests/unit/test_phase2_outcomes_privacy_paths.py` | 49 | M-03, L-01, L-02 |
| Existing safe unit cases | 151 | Prior transaction, integrity, configuration and guard regressions |
| **Final total** | **320** | **0 failed / 0 skipped / 0 warnings** |

`tests/unit/conftest.py` denies real psycopg connections/generators, infrastructure subprocesses
and experiment-client launch by default. Individual tests replace them with isolated fakes.
Filesystem attacks use new temporary project directories under the ignored corrective test
root, never real credentials or database storage. No timing sleeps establish correctness.

Intermediate attempts remain available; their counts must not be added to the final total:

| Attempt | Actual outcome | Meaning |
| --- | --- | --- |
| Existing suite | 151 passed | Initial compatibility check after core edits |
| First expanded | 296 passed, 4 failed, 2 warnings | Exposed timeout exception conversion plus test context/fake-driver defects |
| Second expanded | 300 passed | Corrected timeout propagation and fixtures |
| Third expanded | 304 passed, 4 failed | Sandbox denied socket send; new fixtures lacked imports/backend PID |
| Fourth expanded | 308 passed | In-memory IPC fixture and corrected test data |
| Two schema/coverage checkpoints | 312 passed each | New schema and redaction verified |
| Publication edge checkpoint | 314 passed, 1 failed | Exposed misleading post-publication cleanup message |
| Added timeout classification checkpoint | 315 passed, 1 failed | Same remaining cleanup diagnostic regression |
| Pre-closure | 316 passed | Corrected publication diagnostic |
| Final | 320 passed | Bounded metadata commands and inherited-pipe cleanup regressions |

All full unit outputs and exact sanitized command metadata are in the
[command inventory](evidence/phase2-corrections/commands.md). A socket permission failure is
not a successful real IPC check; the final protocol test uses in-memory sockets.

## Deliberately unexecuted checks

| Check | Status / required authorization |
| --- | --- |
| 42 Phase 1 database integration regressions | NOT RUN; requires exclusive verified test-table resets and its restart scope |
| Three corrected WAL/client scenarios | NOT RUN; requires new synthetic application writes and owned-client execution |
| Four SIGKILL/recovery cases | NOT RUN; requires new approval for the exact target and number of cycles |
| Fresh Compose startup | NOT RUN; requires a separately verified absent resource identity; existing experiment cluster must not be recreated |
| Real native psycopg timeout and new IPC path against PostgreSQL | NOT RUN; covered only by mocked/unit behavior here |
| Protected Phase 1 SQL comparison | NOT RUN; protected labs were not started or contacted |
| Python 3.12/3.13 and other platforms | Unverified; no installation or compatibility claim added |

No new WAL, recovery-time, balance or throughput measurement was produced. The historical
60-transfer/120-ledger-entry snapshot remains evidence of the original implementation only.

## Evidence preservation, privacy and Git

The baseline was hashed before editing. All **288 protected baseline paths** remain identical,
including existing evidence, integration tests, financial SQL, original Compose/bootstrap,
requirements lock, transfer and integrity implementation. The original master specification
and public technical specification are preserved. All ten historical run directories, their
100 manifest-listed artifacts, 40 older privacy derivatives and 24 original Phase 2 command
pairs retain their hashes. The original 334-entry Phase 2 public manifest is checked against
its baseline snapshot; it is intentionally not regenerated for edited source.

No Docker command, PostgreSQL connection, reset, restart or signal was executed against a real
resource. Resource-preservation claims for this session are limited to untouched code/evidence
and absence of infrastructure actions; no fresh SQL-content comparison is claimed.
The new [corrective evidence](evidence/phase2-corrections/README.md) has separate provenance,
validation and current-file checksums. Synthetic privacy fixtures are explicitly artificial;
no actual password, token, personal home path or private configuration value is published.

The exact modified/new path list is in
[changed-files.txt](evidence/phase2-corrections/changed-files.txt). Scope includes eight affected
engineering documents, this focused report, the source/script corrections and their regressions.
Two existing test fixtures were
updated to mock the bounded runner, preserving their original assertions.
No Phase 3 backup/PITR/replication/failover component, dependency or license was added.
`Fase_2` remains at the supplied baseline; the index is empty and `main` is unchanged.
The final static check resolved 230 local Markdown references, including two heading anchors,
with zero broken targets, and verified 390 entries in the new current-file manifest.

Tracked `git diff --check` passes. Four new failed-test terminal derivatives intentionally
retain **32 trailing-whitespace lines** (20/8/2/2); untracked captures are outside that check.
Their bytes and hashes are preserved. Review exact-path evidence whitespace attributes before
future staging; no global whitespace exception or historical rewrite was applied here.
The initial static probe is retained separately because its newly linked validation target
had not yet been written; the subsequent completed probe passed. These are static evidence
checks, not additional pytest cases.

## Acceptance recommendation

The seven findings are corrected and the safe regression suite is green. The correction set
is ready for independent technical review. Full updated Phase 2 runtime acceptance remains
**PARTIAL / pending authorized integration**, because supervision, IPC, driver timeout and
bootstrap behavior changed and those real-resource checks were expressly excluded.
Do not reuse historical green integration output as proof for this revised executable code.

Suggested commit message (not executed):

```text
fix: harden Phase 2 authorization, evidence publication and execution safety
```
