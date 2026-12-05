# Phase 2 pre-PR audit remediation

Validation date: 2026-10-26 UTC. Scope: AUD-01 through AUD-05 only. The corrective package is
ready for independent review with documented experimental limits. Complete Phase 2 runtime
acceptance remains **PARTIAL**, and merge remains blocked pending independent approval and
disposition of the unverified requirements below. No Phase 3 work is included.

## Git and evidence boundary

Branch `Fase_2`, HEAD `3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`; protected `main`
`a390c8da9a31dd3f1871b637493d6f59d1545195`. Tracked files and index were initially clean.
One pre-existing untracked local session document was preserved and excluded from the reviewed
public selection. These remediation changes remain uncommitted and unstaged; no branch switch,
reset, push, PR or merge was performed.

The closure documentation was already published at HEAD. Its actual runtime harness ran once
at `52e7cf985fda7a1da9737cce721743adbd25d98b`. Gate B and historical server-crash evidence
remain attributed to their original executions. Later source edits do not acquire experimental
validation from old source hashes. The financial protocol, SQL, Compose and CR-LOAD behavior
are unchanged by this remediation.

## Finding disposition

| ID | Root cause | Correction | Verification | Remaining limit |
| --- | --- | --- | --- | --- |
| AUD-01 | Injector trusted truthiness | `crash_safety.py` rejects every non-bool before fault planning; False plans, True retains the complete plan and final identity check | Eight malformed inputs, separate False/True paths, changed-target and plan-rejection regressions; process/signal spies | Mocked execution only; no real fault authorized |
| AUD-02 | Gated transactions were insufficient evidence of sustained load | Catalog, limitations and acceptance matrix distinguish historical open transactions/acknowledged commits from unverified sustained activity and current runtime | Original control flow/evidence inspection; separate design proposal | Experiment remains NOT VERIFIED; CR-LOAD behavior unchanged |
| AUD-03 | HEAD was a moving preservation baseline | Verifier selects original protected paths from the immutable approved Phase 1 SHA, reads baseline blobs and rejects changes/missing files before infrastructure access | 17 isolated mocked-Git cases, including committed changes, deletion, symlinks, malformed/unavailable tree/blob and import safety | Full live preservation verifier NOT RUN |
| AUD-04 | Current documentation retained pre-publication wording | Published closure, executed runtime revision, current HEAD and pending remediation state are named separately | Local references, source/hash attribution and document review | Crash recovery and clean startup still unverified |
| AUD-05 | Historical terminal whitespace entered the merge diff | Eleven exact capture paths exempt only their diagnosed blank-at-eol or blank-at-eof category | Complete branch/pending diff checks and byte/hash preservation | Exceptions must accompany the future commit; no global relaxation |

The preservation function is import-safe. The existing Docker metadata, authenticated SQL,
role and master-specification protections remain in main(), after the immutable file check.
There is no fallback to HEAD. The selected original Phase 1 file count remains 124; Phase 2
evidence is excluded. Only the historical provenance README keeps its prior intentional
exception. Git objects are read using a fixed SHA and argument arrays, with NUL-delimited
tree paths, path validation and explicit failures for unavailable data.

## Actual safe verification

The final complete unit suite passed **413 cases in 1.94s**, with zero failures, errors or
skips: the previous 385 cases plus 28 new regressions. The existing False-path test was also
strengthened and is not counted as a new case. Ruff check passed; format check reported 46
files already formatted. All 46 Python files parsed and four Bash syntax checks passed.
New mocked-Git tests cover 17 cases; direct injector tests add 11 cases.

The first safe unit run also passed 413 cases. Initial lint/format checks found three long
lines in two edited Python files; those formatting-only issues were corrected, then all final
checks passed. Intermediate outputs remain private and are not additional passing cases.
See [complete final unit output](evidence/phase2-audit-remediation/unit-output.txt) and
[machine-readable checks/provenance](evidence/phase2-audit-remediation/checks.json).

Both `git diff --check main...Fase_2` and `git diff --check main` pass under the narrowly
scoped attributes. Previously the branch diff reported 32 trailing-space lines in four
captures and seven final blank lines in seven captures. Every original capture and historical
manifest retains its bytes. No whitespace control for source, SQL, tests or ordinary Markdown
was disabled. New untracked public text is checked separately before manifest generation.

No PostgreSQL/Docker operation, real runtime harness, integration suite, financial write,
reset, startup, restart or signal experiment was executed. Unit authorization paths use mocks;
their True values do not grant or exercise live fault permission. No dependency was installed.

## Phase 2 acceptance reassessment

The [detailed closure matrix](phase2-closure.md#acceptance-matrix) retains its recorded evidence
boundaries. Current acceptance is reassessed as follows; PASS refers only to the stated scope.

| Requirement | Current assessment | Basis and boundary |
| --- | --- | --- |
| Independent lab identity, loopback, role and volume isolation | PASS WITH LIMITATIONS | Configuration/guards and historical observations; no live reinspection |
| Phase 1 transaction protocol and financial invariants | PASS WITH LIMITATIONS | Unchanged source/SQL, historical 41 financial regressions; no new SQL execution |
| WAL interfaces, LSN/checkpoint/configuration observations | PASS WITH LIMITATIONS | Historical supported PostgreSQL 18 observations; cluster-wide successive samples |
| fsync/synchronous_commit/full_page_writes | PASS WITH LIMITATIONS | Recorded on; not remeasured or a hardware-flush guarantee |
| Scenario identity, seed, event timing, ACK/effect separation | PASS | Inspected records, source and immutable evidence |
| Strict fault authorization and target rejection | PASS | Existing guards plus direct malformed-input mocked regressions |
| Normal/abrupt client termination before COMMIT | PASS WITH LIMITATIONS | Historical Gate B CR-01; no new client run |
| Exception rollback, UUID idempotency and exact ledger | PASS WITH LIMITATIONS | Unchanged protocol, safe regressions and historical SQL evidence |
| Concurrent open transactions at failure | PASS WITH LIMITATIONS | VERIFIED within the two historical gated CR-LOAD runs |
| Previously acknowledged commits after historical crashes | PASS WITH LIMITATIONS | VERIFIED within four historical cycles; exact recovered snapshots |
| Repeated fixed-seed historical recovery and recovery logs | PASS WITH LIMITATIONS | Two CR-02/two CR-LOAD cycles before runtime corrections |
| Current corrected server-crash/recovery runtime | NOT VERIFIED | No new CR-02/CR-LOAD execution |
| Sustained arrival and COMMIT activity during failure | NOT VERIFIED | Workers are gated; future proposal is design only |
| Driver ACK followed by lost caller response/reconciliation | PASS WITH LIMITATIONS | Historical CR-03; original UUID reconciled |
| True server-to-driver lost ACK | NOT VERIFIED | Driver doubles do not demonstrate actual wire ACK loss |
| Native SQL/IPC deadlines and owned-helper cleanup | PASS WITH LIMITATIONS | One recorded real harness sample at 52e7cf9; no rerun |
| Strict Compose model and bootstrap authorization | PASS WITH LIMITATIONS | Adversarial units and recorded renderer acceptance |
| Fresh corrected bootstrap in a new independent lab | NOT VERIFIED | No new clean startup |
| Atomic evidence publication and historical provenance | PASS WITH LIMITATIONS | Safe failure regressions, hashes and retained original records |
| Protected Phase 1 files and resource preservation | PASS WITH LIMITATIONS | Immutable file comparison and historical stopped-resource metadata; protected SQL not reread |
| Public privacy, current references and manifest | PASS WITH LIMITATIONS | Scoped static checks; not universal secret discovery |
| Physical power loss or storage failure | NOT VERIFIED | Container SIGKILL is a distinct failure model |
| Live pg_waldump and Python 3.12/3.13 | NOT VERIFIED | Outside executed observations |
| Backup/PITR, replication/failover and showcase | NOT APPLICABLE | Phases 3–5 remain unimplemented |

## Publication and next review

The [current evidence index](evidence/phase2-audit-remediation/README.md) defines canonical
manifest generation and immutable historical snapshots. The [proposed paths](evidence/phase2-audit-remediation/proposed-files.txt)
are the complete reviewed staging proposal; no staging was performed. Private files and the
pre-existing session document are excluded. The master specification is unchanged.

Suggested commit: `fix: close Phase 2 pre-PR audit findings`.
PR readiness: **READY FOR PR WITH DOCUMENTED LIMITATIONS**, subject to external review and
separate explicit Git publication approval. Merge remains blocked until independent approval
and explicit disposition of current crash recovery, sustained load and fresh bootstrap gates.
The [future sustained-load design](phase2-sustained-load-proposal.md) does not authorize its
implementation or execution. No missing experiment is reclassified as passed.
