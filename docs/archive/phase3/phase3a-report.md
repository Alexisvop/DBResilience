# Phase 3A engineering report

Current corrections are recorded in [Phase 3A safety remediation](phase3a-remediation.md).
A3-01 through A3-05 have focused regressions; all runtime locks remain active. The original
record below retains its historical measurements. Its 593-case result is not the current
corrected-source validation result.

Validation date: 2026-10-26 UTC. Status: **IMPLEMENTED FOR EXTERNAL REVIEW; RUNTIME NOT VERIFIED**.
This stage supplies architecture/configuration, locked command planning, restore guard
contracts and simulated tests. It does not complete Phase 3. The
[architecture and procedure](../../phase3-architecture.md) define the execution boundary.

## Verified Git baseline

Origin is `https://github.com/Alexisvop/DBResilience.git`.
[PR #1](https://github.com/Alexisvop/DBResilience/pull/1) was confirmed merged at
2026-10-26T07:47:21Z, merge commit `4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`.
Initial branch Fase_2 was clean at `9c3257e6220da2e6cce65465a380182f45009b32`;
index/nonignored untracked list were empty and no merge/rebase was active. Fetch updated
origin/main from a390c8d to the expected merge. The PR was squash-merged: the old Fase_2
commit is not an ancestor of the new main. The old tip and merged tree differ only by the
added safe CI workflow; baseline selection used the verified merged SHA, not branch ancestry.
Fase_3 was created directly at the merge without remote tracking. Local main remains at
`a390c8da9a31dd3f1871b637493d6f59d1545195`; it was not modified or switched to.

Git network access and branch creation initially failed under the sandbox. Their separately
approved retries succeeded. No reset, clean, staging, commit, push, PR or merge was performed.
Ignored PROJECT_SPEC.md still matches SHA-256
`11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615`.
Its relevant requirements were consulted without public copying. The complete technical
specification and relevant Phase 1 reproducibility/architecture/security and Phase 2
closure/remediation/limitations were read. Earlier runtime limitations remain in force.

## Actual environment and protected resources

| Item | Observed value |
| --- | --- |
| OS / architecture / kernel | Arch Linux rolling / x86_64 / 7.2.11-arch1-1 |
| Execution shell / SHELL | Bash / /usr/bin/bash |
| Fish | Installed, 4.9.3; not used |
| Python / venv | CPython 3.14.8; existing .venv with distinct sys.prefix from /usr |
| pytest / Ruff | 9.1.1 / 0.17.2; no dependency changes |
| Host psql / pgBackRest | Both absent; no installation attempted |
| Docker client / Engine / Compose | 29.9.2 / 29.9.2 / 5.6.1 |
| Git | 2.56.0 |
| Workspace filesystem | 116426747904 bytes total; 3393585152 available at recorded preflight, about 3.16 GiB, 97% used |
| RAM / available RAM | 7819336 / 2411100 KiB at recorded preflight, about 7.46 / 2.30 GiB |
| Swap | About 4 GiB total |
| Proposed ports | No listener observed on 55435/55436; recheck before future start, no reservation made |

Read-only Docker access required sandbox approval. Protected stopped PostgreSQL resources:

| Container | ID prefix | Volume | Configured loopback port |
| --- | --- | --- | --- |
| dbresilience_lab-postgres-1 | dd402dfe6fce | dbresilience_lab_pgdata | 55432 |
| dbresilience_fresh_phase1_20261024-postgres-1 | d28803f46f60 | dbresilience_fresh_phase1_20261024_pgdata | 55433 |
| dbresilience_phase2_crash-postgres-1 | f4f0527322c9 | dbresilience_phase2_crash_pgdata | 55434 |

Their networks also exist. Unrelated stopped legacy containers and a database volume/network
were observed only in inventory; no contents were accessed. No Phase 3 resources or
pgBackRest image existed. Restricted inspect output, labels/mounts/port configuration and
existing image metadata remain private. No SQL or stopped-volume content was accessed;
metadata comparisons cannot establish new financial-row preservation evidence.

Low workspace free space blocks runtime authorization until Docker storage location, both
filesystem capacities, backup/restore size, WAL growth and headroom are checked. No resource
was deleted. Host clients are optional for the chosen architecture. No host package,
service, group or permission changes occurred. The architecture documents the minimal
separately authorized client/container package approach.

## Implementation and checks

The proposed image extends the existing official PostgreSQL 18.6 digest and pins PGDG
pgBackRest `2.60.0-1.pgdg12+1`. Official release, PostgreSQL 18 compatibility and package
availability were checked; see [packaging decision](../../phase3-architecture.md#packaging-decision-and-compatibility).
No image was pulled/built and no new digest is claimed. The reserved version-specific local
tag uses pull_policy=never and requires immutable enrollment before later runtime work.

`backup.py` plans stanza-create/check/full/info/verify/repository/archive commands and supplies
bounded version probes, native-info validation and archive observations. `recovery.py`
implements isolated restore preparation, target semantics and RPO/RTO calculations.
`backup_safety.py` validates identities, mounts/labels, absence of existing resources,
empty approved destination, credentials, traversal/symlinks and capacity. The CLI is dry-run
by default and refuses --execute. Compose services independently exit 78 on startup.

Repository, archive, primary and recovery volumes are separate, with exact names/labels and
loopback ports defined in the [resource table](../../phase3-architecture.md#isolation-and-storage).
This remains one host failure domain. Archive failures propagate; archiving is synchronous,
no dropping queue is configured and automatic expiration is off. Restore plans require an
explicit backup/target/timeline, --no-delta and pause-at-target. No promotion is automatic.

| Check | Actual result and boundary |
| --- | --- |
| Complete safe unit suite | 593 passed, 0 failed, 0 skipped, 2.06s |
| Phase 3 subset | 180 passed, 0 failed, 0 skipped, 0.29s; included in 593 |
| Ruff check | Passed |
| Ruff format check | 53 files already formatted |
| Compose config --quiet | Passed with both profiles and /dev/null env file; no resource creation |
| Full backup planner | Exit 0; dry_run=true, executed=false |
| Planner --execute | Expected refusal, exit 2; no subprocess/database access |
| Python/shell syntax, JSON, local Markdown links, privacy, whitespace | Final [checks](../../evidence/phase3a/checks.json) and [evidence](../../evidence/phase3a/README.md) |

Earlier units passed 583 before six repository-permission cases and four strict metadata regressions were added. Initial Ruff imports/long-line/format checks failed; shared
fixtures were moved into conftest and new code formatted. All full intermediate outputs and
exit codes remain private. The unit isolation fixture now also denies real pgBackRest and
postgres launches while retaining earlier PostgreSQL/Docker/client protections. Financial
code, SQL, locks and Phase 1/2 Compose/initialization files remain unchanged.

## Negative coverage

All 180 added cases use mocks, synthetic native-info structures, fake executables or
temporary directories. The focused run is a subset of the full suite, not an extra 180 cases.

| Required failure | Safe coverage |
| --- | --- |
| Missing required WAL | Restore preparation refuses false/unverified WAL availability |
| Unavailable archive | Archive-health/native-info status refusal |
| Archive command failure | Actual shell propagates fake binary exit 1/28/72/103 |
| Corrupt metadata / incomplete backup | Invalid JSON/shape, missing stop/WAL, backup error/type/selection checks |
| Invalid target | Name/path/shell text, non-UTC/invalid time, unsupported kind/exclusivity/timeline and pre-backup target |
| Unsafe/nonempty destination | Primary/outside-path refusal; real temporary nonempty/symlink/traversal checks |
| Existing container/volume/network | Precreation collision refusal and restore existence checks |
| Wrong labels/stanza/cluster/major/repository | Adversarial normalized resources and metadata substitutions |
| Unknown binds / writable repository | Extra socket/bind and incorrect primary/recovery volume mounts |
| Storage / permission errors | Invalid/insufficient budgets, unsafe directory modes, synthetic PermissionError |
| Invalid/absent credentials | Missing/public/malformed/directory/symlink/hardlink/outside-path fixtures |
| Unsupported pgBackRest | Exact supported-version identity policy |
| Failed/timed-out subprocess | Mocked bounded probes, fixed errors without synthetic secret exposure |

These are refusal/contract tests, not real corruption, disk-full, recovery or version-execution
results. Required native runtime behaviors remain NOT VERIFIED.

## Evidence, limitations and next gate

Private full command outputs and exit codes: `.local/phase3/command-*/`.
Private baseline record: `.local/phase3/baseline.json`. Public selected complete sanitized
check outputs, command argv, provenance/hashes, source hashes and actual changed files:
[evidence index](../../evidence/phase3a/README.md), [command ledger](../../evidence/phase3a/commands.json),
[file inventory](../../evidence/phase3a/files.txt). Initial unrecorded read-only inspection commands
and sandbox retries are identified separately; no retrospective capture is invented.

BK-01/PITR-01/PITR-02, real continuous archiving, repository permissions, bootstrap, target
reachability and RPO/RTO are **NOT VERIFIED**. The authenticated Docker adapter, immutable
image/container/volume enrollment, worker inode/mount revalidation, permission provisioning,
independent credential/marker bootstrap and Phase 3 financial integration are intentionally
absent from the executable surface. Host credential and container path checks require
different contexts in that later adapter. Supplied observation dictionaries are planning
fixtures, not execution proof. These limits make execution locks necessary.

RPO counts acknowledged UUID exclusions and keeps uncertain outcomes separate. Its optional
time window uses client ACK observations with uncertainty, not schema transaction-start
timestamps. RTO uses monotonic decision/preparation/restore/startup/validation intervals,
ending only after verified readiness/integrity. Backup duration is separate. No real
measurement exists. Complete future evidence fields and the A–O procedure are in the
[architecture](../../phase3-architecture.md#rporto-and-evidence-methodology).

**NOT RUN:** image pull/build/package installation; PostgreSQL start/stop/restart; Compose
up/down; stanza-create/check against live PG; physical backup/real repository verification;
WAL archiving/modification; restore; SQL seed/transfers/deletion/truncation; crash tests;
Phase 4/5 work; Git staging/commit/push/PR/merge. No backup/WAL file was damaged or deleted.

The next gate is independent technical review of this diff and evidence. After findings
are resolved, request separate authorization for storage preparation, package review/build,
the reviewed runtime adapter and target-specific bootstrap/backup/restore execution. Subsequent
implementation requires separate approval. Suggested future commit, only after review and Git permission:
`feat: add isolated Phase 3 backup and PITR foundations`.

## Stage 3A acceptance matrix

| Criterion | Assessment | Evidence / limit |
| --- | --- | --- |
| Verified merged baseline, separate branch, unchanged main/index | PASS | Git checks; no publication |
| Host/resource/port preflight | PASS WITH LIMITATIONS | Read-only inventory; port observation expires; no SQL |
| Official versions/package compatibility | PASS FOR DESIGN | Official sources/existing image; new installation NOT VERIFIED |
| Independent labeled storage and services | PASS FOR DESIGN | Compose; same-host failure boundary explicit |
| Backup/WAL/restore planning and execution opt-in boundary | PASS | Dry-run and unconditional 3A execution locks |
| Restore safety and negative cases | PASS FOR PLANNING | 180 safe cases; authenticated runtime enrollment NOT IMPLEMENTED |
| RPO/RTO/procedure | PASS FOR DESIGN | UUID exclusions and monotonic intervals; no measurements |
| Unit/static/security validation | PASS WITH DOCUMENTED SCOPE | Linked outputs/checks; no real recovery proof |
| BK-01 / PITR-01 / PITR-02 execution | NOT VERIFIED | No live operations |
| Capacity/final image digest/runtime adapter | BLOCKED FOR RUNTIME | Storage/artifact/implementation gates remain |
| External technical audit | PENDING | Phase 3 is not complete |
