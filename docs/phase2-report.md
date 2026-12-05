# Phase 2 implementation and validation report

## Current corrective status

The [recorded Phase 2 closure](phase2-closure.md), validated on 2026-10-26 UTC, was published
in `3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`. Its assessment was **PASS WITH DOCUMENTED
LIMITATIONS**; the independent pre-PR audit subsequently required AUD-01 through AUD-05
corrections. See [audit remediation](phase2-audit-remediation.md) for their current status,
safe verification and publication boundary. These remediation changes are pending Git review.
The runtime harness passed once at `52e7cf985fda7a1da9737cce721743adbd25d98b` with 385
unit cases at that closure. No new runtime harness or server SIGKILL is claimed here.

Concurrent open transactions and previously acknowledged commits are verified within the
historical CR-LOAD evidence. Sustained arrival/COMMIT activity during failure, the current
corrected server-crash runtime and a fresh corrected bootstrap remain **NOT VERIFIED**.

The initial execution below is historical. Its implementation was subsequently published on
`Fase_2` as `e5bd1d8761d94fc5ab32dd6fd7f03bcc5a93a8a8`. The independent audit required seven
corrections; their implementation, safe test results and remaining verification limits are
in the [corrective report](phase2-corrective-report.md). They were subsequently published as
`33c82f4abbbac6bd5bffe10b40fa65adfaf3ed76`; reviewed harness corrections were published as
`52e7cf985fda7a1da9737cce721743adbd25d98b`. `main` remains at
`a390c8da9a31dd3f1871b637493d6f59d1545195`.
No new database mutation, container lifecycle operation or SIGKILL was performed during
correction. Historical integration results below do not validate the changed runtime.

## Historical initial execution

Validation date: 2026-10-25 UTC. Scope: WAL inspection and crash consistency only.
At that checkpoint, Phase 2 was assessed within the process/container failure model below;
changes were uncommitted for external audit. No Phase 3 functionality, staging, commit or push
occurred during that initial execution. The subsequent publication revisions are listed above.

## Baseline and architecture

The documentation cleanup was already committed as `a390c8da9a31dd3f1871b637493d6f59d1545195`
(`Documentos`) and synchronized on `main`. The original master specification and all five
technical phases were reviewed before implementation. Phase 1 transfer/ledger SQL and
transaction logic remain unchanged. Phase-aware configuration defaults to 1 and reserves
one exact Phase 2 project. Read-only WAL inspection, target guards, client orchestration and
evidence recording are separate modules; no web framework or dependency was added.

See [architecture](architecture.md), [WAL/recovery guide](wal-and-crash-recovery.md),
[scenario definitions](experiments.md) and [safety](security-and-safety.md).

## Environment and isolated target

| Item | Verified value |
| --- | --- |
| OS / architecture | Arch Linux rolling / x86_64 |
| Kernel | 7.2.11-arch1-1 |
| Python | CPython 3.14.8 |
| psycopg / binary | 3.3.6 / 3.3.6 |
| pytest / Ruff | 9.1.1 / 0.17.2 |
| pip / setuptools | 26.2.1 / 84.2.1 |
| Git | 2.56.0 |
| Docker client/server / API | 29.9.2 / 29.9.2 / 1.56 |
| Compose | 5.6.1 |
| PostgreSQL / pg_waldump | 18.6 (Debian 18.6-1.pgdg12+2), amd64 |
| Compose project | `dbresilience_phase2_crash` |
| Container | `dbresilience_phase2_crash-postgres-1` |
| Container ID | `f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851` |
| Cluster identifier | `7700426461194825772` |
| Volume / network | `dbresilience_phase2_crash_pgdata` / `dbresilience_phase2_crash_lab` |
| Host endpoint | `127.0.0.1:55434` |
| Mount / PGDATA | `/var/lib/postgresql` / `/var/lib/postgresql/18/docker` |

Pinned image:
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
Bootstrap checked absent resources, distinct private credentials and marker, free port,
3,592,956 KiB available memory and 15,343,935,488 free Docker-storage bytes. These are
point-in-time observations, not reserved capacity. The application role remains restricted.
Evidence: [environment](evidence/phase2/commands/environment-36ed4f54-935b-4c52-b943-eab6c58bbec7/output.txt), [bootstrap](evidence/phase2/commands/bootstrap-3b70fea7-008b-47f8-b09e-bc3b4cb0d24e/output.txt),
[roles and preservation](evidence/phase2/commands/preservation-closure-3d45f941-598a-417a-ab4c-2fe663e3b678/output.txt).

## Actual test execution

| Group | Passed | Failed | Skipped in that invocation | Full output |
| --- | ---: | ---: | ---: | --- |
| Unit plus opted-out scenario groups | 151 | 0 | 7 | [1.23s](evidence/phase2/commands/unit-precrash-48b0bc8a-a551-414e-b482-8208cc0f8643/output.txt) |
| Phase 1 integration regression on Phase 2 test database | 42 | 0 | 0 | [16.98s](evidence/phase2/commands/phase1-regression-d8240759-ea05-48d1-a619-afe390980856/output.txt) |
| Non-SIGKILL Phase 2 integration | 3 | 0 | 0 | [3.30s](evidence/phase2/commands/observations-regression-b9feb19b-6c64-4700-8136-a4ccbda63db6/output.txt) |
| Explicitly authorized crash integration | 4 | 0 | 0 | [31.69s](evidence/phase2/commands/authorized-crash-cycles-c33d1fd1-9dff-4b09-949d-af8900a42247/output.txt) |

There are 200 distinct passing cases across the executed groups. The seven skips in the
unit/opt-out invocation are reported as skips; those scenario groups subsequently ran
separately under their explicit flags. Earlier 126/147-pass unit runs are intermediate
evidence, not additional distinct cases. Three successful manual scenarios preceded their
integration repeats and are not added to the pytest count. Timings are observations, not
performance benchmarks. Unit driver doubles do not prove real database commits.

Ruff check [passed](evidence/phase2/commands/ruff-corrected-e72b7286-46b9-420b-b9b0-8f64511d17cf/output.txt); format check reported
[32 files already formatted](evidence/phase2/commands/format-final-08e005ce-5446-48cb-aeb9-227c6fc1a864/output.txt). Existing pinned dependencies passed
`pip check`; no installations or upgrades were performed.

## Scenario results and full evidence

| Scenario / run | Result | Final transfer count | Cluster insert-LSN movement (bytes) |
| --- | --- | ---: | ---: |
| [WAL-01 / b92d6194-9dd1-4be1-912f-cdb7bf885668](evidence/phase2/runs/WAL-01-b92d6194-9dd1-4be1-912f-cdb7bf885668/result.json) | passed | 4 | 5608 |
| [CR-01 / 31dd5894-0ffa-4e5d-8bc2-fe6d12644600](evidence/phase2/runs/CR-01-31dd5894-0ffa-4e5d-8bc2-fe6d12644600/result.json) | passed | 4 | 2112 |
| [CR-03 / 876a53a6-2d6f-43b3-8f8c-ad7c5ab13108](evidence/phase2/runs/CR-03-876a53a6-2d6f-43b3-8f8c-ad7c5ab13108/result.json) | passed | 5 | 1112 |
| [WAL-01 / 88cca750-af4c-4e96-8c23-3d8818188ffa](evidence/phase2/runs/WAL-01-88cca750-af4c-4e96-8c23-3d8818188ffa/result.json) | passed | 9 | 4400 |
| [CR-01 / 3c86cbbe-aa05-4eda-838a-2f0dced2dab8](evidence/phase2/runs/CR-01-3c86cbbe-aa05-4eda-838a-2f0dced2dab8/result.json) | passed | 9 | 2112 |
| [CR-03 / da1d789e-ba95-4dcb-a051-01075ee68474](evidence/phase2/runs/CR-03-da1d789e-ba95-4dcb-a051-01075ee68474/result.json) | passed | 10 | 1080 |
| [CR-02 / feaf8a44-48c9-4526-985f-06e727db9993](evidence/phase2/runs/CR-02-feaf8a44-48c9-4526-985f-06e727db9993/result.json) | passed | 13 | 12504 |
| [CR-LOAD / 1b98194c-10f1-4020-8428-6451c4ce017d](evidence/phase2/runs/CR-LOAD-1b98194c-10f1-4020-8428-6451c4ce017d/result.json) | passed | 35 | 40104 |
| [CR-02 / 97889913-3213-46a6-8f9e-c5810963f545](evidence/phase2/runs/CR-02-97889913-3213-46a6-8f9e-c5810963f545/result.json) | passed | 38 | 15248 |
| [CR-LOAD / 16f34d46-3bc9-44d3-a4f9-91de8ff6960e](evidence/phase2/runs/CR-LOAD-16f34d46-3bc9-44d3-a4f9-91de8ff6960e/result.json) | passed | 60 | 57944 |

Each scenario ran twice with seed 20261024 and new run-scoped UUIDs. All ten run records
passed their stated assertions. Every run retains full before/after snapshots, event times,
WAL/configuration observations and source hashes. The Git SHA is the Phase 1 documentation
baseline; `working_tree_dirty=true` and executed-source hashes identify uncommitted Phase 2 code.

### WAL-01

The first successful run advanced insert/write/flush from `0/218AB58` to `0/218C140`;
the repeat advanced from `0/21D25A8` to `0/21D36D8`. The cluster-wide movements were 5608
and 4400 bytes. WAL record counters changed 36024→36086 and 36351→36411. Neither short
window observed an increase in `num_done` (0→0). No forced CHECKPOINT or statistics reset
was performed. These observations include background/failed-transaction WAL and are not
exact bytes per committed transfer. Full checkpoint/control state is in each WAL JSON.

`fsync`, `synchronous_commit` and `full_page_writes` were `on`; `wal_level=replica`,
`wal_sync_method=fdatasync`. No replication was configured. `pg_waldump --version` was
verified; live WAL dumping was not attempted because active-cluster interpretation is limited.

### CR-01 and CR-03

CR-01 used separate owned processes for graceful pre-COMMIT interruption and abrupt
`os._exit(73)`. IPC proved two uncommitted ledger rows and no sent COMMIT; the server
confirmed idle-in-transaction state. Other connections saw the prior complete snapshot,
which remained exactly equal after each backend disappeared.

CR-03 terminated an actual client after the driver received COMMIT ACK but before response
delivery to the supervising caller. The caller outcome was unknown and the original UUID
reconciled to one confirmed transfer. This is **not** real PostgreSQL-to-driver lost-ACK
reproduction. SQLSTATE 40003/08007, no-state failures and KeyboardInterrupt classifications
are separately covered by the retained Phase 1 unit simulations.

### CR-02 and bounded concurrent workload

Exactly four approved commands targeted the same full container ID:

```bash
docker kill --signal SIGKILL f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851
```

Each cycle recorded exit status 0, revalidated the stopped target and started that same ID
with its existing volume. Recovery logs show interruption, redo and ready-to-accept-connections
messages. Complete pre-crash snapshots matched recovered state before any reconciliation.
Observed `docker start`→authenticated-readiness intervals were 5.5709, 5.7103, 5.7028 and
5.7454 seconds in execution order. These exclude fault time and final integrity validation;
they are not an end-to-end RTO or an availability guarantee.

Each load run had two workers, 22 initial requests, twenty acknowledged before failure,
two client-classified unknown outcomes and zero rejections. Both final transactions were
server-observed open and held before COMMIT. After recovery, the same two UUIDs were
retried and replayed; there was no double debit. The orchestrator knew COMMIT had not been
sent at the fault boundary even though the client classified its later failure as unknown.
This deterministic case must not be described as genuine in-flight server ACK loss.

## Integrity and protected-resource evidence

Final application state: **10 accounts, 60 confirmed transfers, 120 exact ledger entries,
1,000,000 cents total**. Negative accounts, unreconciled balances and unbalanced transfers:
**zero**. The independent reference model checks exact UUID sets, payloads, balance effects
and signed ledger pairs; snapshot equality covers all persisted row fields during recovery.
Final snapshot SHA-256:
`20d62b03cb62f5d3b2895e777e00e70523d614d8e64137612c340489515ec097`.

The protected `dbresilience_lab` and `dbresilience_fresh_phase1_20261024` containers were
already stopped normally before this work. Their full container state, IDs/start/finish
timestamps/restart counts/mounts/labels and volume metadata remained identical. Neither was
started, stopped, restarted, reset or used for the crash tests. Current SQL before/after
comparison is **NOT RUN** because they remained stopped; metadata preservation is not a new
SQL-content verification. The Phase 2 test fixture reset only its own `dbresilience_test`.
[Final preservation output](evidence/phase2/commands/preservation-closure-3d45f941-598a-417a-ab4c-2fe663e3b678/output.txt) also verifies 124 unchanged
Phase 1 files, including historical captures, SQL, original Compose, dependencies and transfer
logic. The original local master specification retains its baseline SHA-256.

## Failed, skipped and unverified checks

- Initial protected SQL probe: connection unavailable because the protected labs were stopped;
  no mutation occurred. Current protected SQL comparison remains NOT RUN.
- Initial Ruff attempts: nonzero diagnostics retained, then corrected and rechecked.
- First WAL invocation overlapped normal regression restart and was refused before scenario
  initialization. The subsequent sequential invocation passed; the refusal is not a pass.
- Seven opted-out cases were skipped in the unit invocation; separate opted-in groups passed.
- Physical power loss, host/kernel-cache loss, disk corruption and real server-to-driver
  lost ACK: NOT RUN / not demonstrated. CR-03 results retain that limitation.
- Python 3.12/3.13, other architectures and a new clean-host Python installation: unverified.
- Live `pg_waldump` record analysis and forced checkpoints: not required and not performed.

## Safety, files and repository state

Negative tests cover protected-project overlap, wrong labels/service/image/ports/mounts,
extra containers, ambiguous state, changed enrolled container/cluster/image/volume, Docker
errors, unsafe container options and missing opt-in. Default crash execution is disabled.
Dry-run performs no signal. Credential/marker files and raw captures remain ignored under
private local paths. Public command outputs have explicit derivative provenance/hashes.
The known-secret scanner checks all three installations without printing values.

New implementation: `compose.phase2.yaml`, `infra/postgres/phase2-bootstrap.sh`,
`src/dbresilience/{crash_safety,wal,experiment_evidence,experiments}.py`,
`scripts/{bootstrap_phase2,record_phase2_command,verify_phase2_preservation}.py`,
`tests/unit/test_phase2_{safety,evidence}.py`, `tests/phase2/test_observations.py`,
`tests/crash/test_crash_scenarios.py`. Shared edits: `config.py`, `database.py`, `safety.py`
and the pytest crash marker in `pyproject.toml`. No transfer algorithm or financial SQL changed.

Documentation updates cover README, architecture, testing, safety, limitations, engineering
log and the technical specification scope notice. New WAL guide, experiment catalog, report
and evidence live under `docs/`. The Phase 1 provenance README now explicitly identifies its
unchanged checksum list as the historical documentation-cleanup snapshot.

See [changed-file inventory](evidence/phase2/changed-files.txt),
[exact commands and complete outputs](evidence/phase2/commands.md) and
[evidence provenance/manifests](evidence/phase2/README.md).
At the initial execution checkpoint Git was on `main`; HEAD and origin/main were
`a390c8da9a31dd3f1871b637493d6f59d1545195`. Phase 2 was unstaged and uncommitted at that checkpoint.
No remote was changed, no push performed and no resource/volume deleted.

## Closing documentation and evidence audit

The public working-tree selection contains 335 files: the 156-path baseline plus 179 new
paths, predominantly retained run/command evidence. Twelve tracked paths are modified;
`git diff --stat` reports 214 insertions and 37 deletions before this untracked report.
`git diff --check` exits 0; no trailing whitespace was found in new public files. The index
is empty. No historical experiment bytes or historical manifests were rewritten.

The [validation record](evidence/phase2/validation.json) verifies local documentation links,
100 run artifacts, 24 raw/public command-output pairs and all 40 Phase 1 derivatives.
Known secrets/prefixes, private-key/token patterns and personal absolute paths had zero
findings in the public candidates. Private environment files, identity receipts, original
specification and the virtual environment remain ignored. This is a scoped audit, not a
universal secret-detection guarantee.

The independent [current manifest](evidence/phase2/public-files.sha256) contains 334 entries,
covering the 335-file public tree except itself. Historical Phase 1 manifests remain intact
and retain their original snapshot meaning. Latest completed experiment source hashes match
the final executable implementation; earlier run hashes identify their own recorded versions.

## Historical initial acceptance assessment

| Requirement | Assessment |
| --- | --- |
| Independent identity and protected-resource exclusion | Verified; protected SQL reread explicitly unavailable |
| PostgreSQL 18 WAL/LSN/settings/checkpoint inspection | Verified with supported read-only queries |
| CR-01 no partial committed state | Verified for graceful and abrupt owned-client exits |
| CR-02 acknowledged commit persistence/recovery | Verified twice after authorized container SIGKILL |
| Crash under concurrent workload and reconciliation | Verified twice with observed transaction barriers |
| CR-03 uncertainty and same-key reconciliation | Verified caller-response-loss mechanism; true server-to-driver lost ACK not demonstrated |
| Exact balances, UUIDs and ledger invariants after recovery | Verified in every completed scenario |
| Negative safety tests, dry-run and destructive opt-in | Verified; ordinary pytest skips faults |
| Repeated seed-controlled scenarios and immutable evidence | Verified, two runs per scenario |
| Phase 1 regressions and historical artifact preservation | Verified with stated stopped-lab limitation |
| Scope, reproduction and limitations | Documented; no Phase 3+ implementation |

**Assessment: PASS WITH DOCUMENTED LIMITATIONS for the authorized process/container
failure model, pending external technical audit.** This is not proof of physical disaster
recovery, production durability under hardware faults, or genuine server ACK loss.

Suggested commit message (not executed):

```text
feat: add isolated WAL inspection and guarded crash consistency experiments
```
