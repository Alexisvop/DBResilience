# Engineering log

## 2026-12-05 UTC — Milestone 4 (part 1): CI, results and documentation

The user asked to leave the portfolio and Cloudflare for the end and to stop before them.

- **Results.** `results/catalog.json` holds the hand-maintained verdicts, and
  `src/dbresilience/results.py` builds and validates 20 run records plus
  `results/results.json`. It uses a dependency-free JSON Schema subset. Raw run statuses
  are kept apart from verdicts. CR-LOAD's recorded runs say `passed`, but its verdict
  stays NOT VERIFIED, as the Phase 2 closure decided.
- **Verdict correction.** REPL-02 was corrected to PASS WITH LIMITATIONS: one run cannot
  show the repeatable measurements the specification requires.
- **CI.** It runs the results check, plus a gitleaks job with a pinned, checksum-verified
  binary. The `testing.md` false positive was reworded instead of being fingerprinted by
  line number.
- **Documentation.**
  - The README has new Status, Results and Labs sections.
  - `docs/README.md` maps current guides and historical reports.
  - `architecture.md` now covers all four labs and CI.
  - Historical reports stay in place, because hashed evidence READMEs link to them.

Units: 654 passed.

## 2026-12-05 UTC — Milestone 3: streaming replication and fenced failover

New lab `compose.repl.yaml` (project `dbresilience_repl`, ports 55439/55440, subnet
`172.30.4.0/28`). New image `dbresilience-repl:pg18.6`, the pinned base plus configuration.
Its parts:

- a replication-only role, limited by `pg_hba` to the standby's address;
- a standby entrypoint that only runs `pg_basebackup` on an empty volume, with a slot and
  a passfile;
- asynchronous replication.

Controller `src/dbresilience/replication.py` and CLI `scripts/run_repl.py`, reusing the PITR
run records. `setup_env.py --replication` adds `DBR_REPL_PASSWORD`.

Sequence: up, seed, REPL-01, REPL-03, REPL-02, down.

- **REPL-01:** the first run was marked failed because the sender query used
  `client_addr::text`, which keeps the `/32` mask. It was fixed with `host(client_addr)`
  and a regression test, and the rerun passed. Visibility 14–17 ms; paused-replay lag
  5,256 bytes; catch-up 23 ms.
- **REPL-03:** refused with the primary alive, for all four fencing reasons.
- **REPL-02:** SIGKILL under load (140 ACKed), fence (exited + network disconnect +
  unreachable), drained, promoted to timeline 2, first write OK, single writer. RPO 0/140;
  RTO 4.86 s, of which 3.15 s was the reachability probe timeout.

After the failover, `up` refuses to restart the old primary. Units: 640 passed. Evidence:
[docs/evidence/replication](evidence/replication/README.md).

## 2026-12-05 UTC — Milestone 2: PITR controller and experiments

New controller `src/dbresilience/pitr.py` with CLI `scripts/run_pitr.py`: dry-run by
default and `--execute --confirm dbresilience_pitr`. It validates native identity before
each mutation and writes private run records. `backup_safety`, `backup` and `recovery` were
refactored to the new lab. Added the disposable `pitr02-copy`/`pitr02` services and
volumes (no network).

Sequence: up, stanza, seed, backup, BK-01, reset, PITR-01, reset, PITR-02, ARCH-FAIL, down.

- **Backup:** `20261205-152708F`, validated and verified.
- **BK-01:** passed on the second attempt. The first was refused by pgBackRest (error 031,
  `--target-timeline` with `immediate`) before writing; fixed, with a regression test.
- **PITR-01:** passed. A included, B excluded; RPO 5 ACKed transfers / 0.254 s window;
  RTO 9.75 s.
- **PITR-02:** the first run was marked failed by an over-strict "never ready" criterion.
  PostgreSQL failed visibly, but hot standby accepted read-only connections for ~35 ms
  first. The criterion was corrected with the operator's approval, and the rerun from a
  fresh copy passed. The original archive kept the segment.
- **ARCH-FAIL:** passed. Failure counted, no false success, WAL and `.ready` retained;
  archived again after the modes were restored.

Security fix: the first runs logged raw `docker inspect` output, which includes container
credentials, to private run logs. It was redacted, the logger was changed, and a test was
added. Units: 610 passed. Evidence: [docs/evidence/pitr](evidence/pitr/README.md).

## 2026-12-05 UTC — Milestone 1: PITR lab infrastructure verified

New `compose.pitr.yaml` (project `dbresilience_pitr`, ports 55437/55438) and image
`dbresilience-pitr:pg18.6-pgbackrest2.60.0`. The image keeps the pinned base digest and
pgBackRest package, and bakes in configuration, `init-pitr.sh` and the Phase 1 schema.
`.dockerignore` is an allowlist. `archive_command` calls real `pgbackrest archive-push`
(stanza `pitr`). The pg_hba peer map allows only the OS `postgres` user to act as the
socket administrator. The recovery service runs `postgres` directly so an empty volume
cannot initdb. `backup_safety` constants moved to the new project/stanza/image/ports, and
its unused secret-mount expectation was removed. Credentials were generated with the
existing `setup_env.py` into `.local/pitr/.env`.

The operator authorized build, start, read-only SQL and stop. The build reused the Gate 1
apt layer from the cache. The primary was healthy on its first start. The app role passed
the lab-marker check and DDL was refused. Admin read-only queries confirmed PostgreSQL 18.6,
system identifier 7715837891726467115, checksums, archive/WAL settings and roles. Archive-push
failed visibly with exit 103 before stanza-create, and WAL was retained. The first native
validation failed with `unapproved_mounts` only because Docker reported mounts in a
different order. The validator now compares mounts as a multiset (duplicates and bad
shapes still fail, with a new test); a rerun passed. The stop was clean (exit 0).
Units: 697 passed. Not run: stanza, backup, restore, PITR. See
[backup and PITR](backup-and-pitr.md).

## 2026-12-05 UTC — Milestone 0: gated Phase 3 controller retired

Tagged `fd66662` locally as `phase3-gated-controller`. Removed ten modules (`phase3_bootstrap`,
`phase3_control`, `phase3_provision`, `phase3_transition`, `phase3_retirement`,
`phase3_reconciliation`, `recovery_c`, `backup_runtime`, `backup_capacity`, `backup_process`)
and six scripts, ten unit-test files, `compose.phase3.yaml` and four gate/lock shell scripts.
`private_paths.py` was kept because Phase 2 scripts and tests use it. Kept and unchanged:
`backup_safety.py`, `backup.py`, `recovery.py` and their tests. `tests/unit/conftest.py` lost
only the removed native-connection patch. Moved 17 Phase 3A/3B reports to
`docs/archive/phase3/` with an index explaining the decision, and rewrote links in current
docs.

The Recovery C update notice added in `fd66662` to `docs/evidence/phase3b-recovery-c/README.md`
broke that package's `artifacts.sha256`. It was reverted to the original bytes. All 13 Phase 3
evidence README hashes verify again. Evidence READMEs keep their original back-links,
documented in the archive index. Unit suite: 689 passed (1344 before; 655 belonged to the
removed controller). Ruff lint/format pass. No Docker, SQL, commit or push in this step.

## 2026-12-05 UTC — Recovery C closed; secret scan; documentation status refresh

Read-only `docker inspect` on Fase_3 at 258bdb5 found the Stage C primary stopped. It exited 0
at 2026-10-29 05:58:15 UTC, with `received fast shutdown request`, a shutdown checkpoint at
0/4000028 and `database system is shut down`. The host journal shows a user `systemctl
poweroff` at 05:58:13 UTC: the Docker daemon sent the configured SIGINT while stopping. The
Stage C stop request at 02:38:43 never took effect. A probable but unproven cause is that the
signal was discarded by PID 1 during initialization, while `t=-1` prevented escalation.
Recovery C's shutdown question is resolved; authenticated SQL readiness and Gate 3 remain
incomplete. The readiness refusal is probably the controller misclassifying docker-proxy
connection closes before PostgreSQL listened (hypothesis; original message not retained).

gitleaks 8.30.1 over all 19 commits found five findings; all are reviewed false positives,
now listed in `.gitleaksignore`. A cross-check of 13 real private credential/marker values
against every revision found no match. Unit suite: 1344 passed in 5.54s. Docker is now
29.10.1. Updated README, architecture, security, limitations, testing, Phase 3 architecture
and the experiment status table. Added update notices to superseded Recovery C, Stage C and
documentation-review reports without changing their measurements. Recorded the planned
simplification of the Phase 3 controller and the roadmap to Phases 3–5 (not implemented).
No Docker mutation, signal, SQL, backup, commit or push occurred. See the
[closure report](archive/phase3/phase3b-recovery-c-closure.md).

## 2026-10-29 UTC — Documentation and publication privacy review

On clean Fase_3 at cdf64e37b8fead6f00379961b079d9b3afb9d5f6, aligned the README and current
architecture/security/testing/limitations with the Stage C readiness failure and unresolved
Recovery C shutdown. Replaced conversational AI-review wording in three historical reports
without changing measurements. Audited the 624-file tracked baseline and 19 reachable commits
(708 distinct blobs); no real credential was identified by scoped scans. Historical session,
conversational requirements and author metadata remain a publication privacy decision. See the
[review](documentation-review.md) and its static results. Source, infrastructure, existing
483-file evidence selection, historical manifests and private controls are unchanged. No runtime
inspection, SQL, signal, unit rerun, staging, commit, push or history rewrite occurred.

## 2026-10-29 UTC — Recovery C read-only assessment

Authenticated the exact Stage C incident from its pinned completed manifest and signed
reservation. Independent native samples confirm the final PostgreSQL process remains running;
the prior daemon stop handler's completion cannot be established. No SQL connection or new
signal was issued. Added a GET-only incident assessor with no executable stop route, narrow
owned-endpoint Status.IPAM counter validation and suppressed future SQLSTATE/category recording
without broadening startup retries. New complete safe suite: 1344 passed in 4.41s, zero failed/
skipped, including 25 new cases. Real network preservation now passes the narrowly corrected
guard; actual SQL readiness and shutdown remain unverified. The
[Recovery C report](archive/phase3/phase3b-recovery-c.md) records the blocked review proposal and daemon-wait
uncertainty. Historical evidence, both HOLDs, permits, credentials and PGDATA are preserved.

## 2026-10-29 UTC — Stage C bootstrap refused; shutdown unknown

On clean Fase_3 at ead09aeda49f031dd3aa6e58ff2a3fc91f68425b, fresh >18 GiB/HMAC/native
preflight and dry-run passed. The operator personally answered the new bootstrap TTY challenge.
One approved primary was created (201) and started (204). SQL readiness raised
bootstrap_authentication_or_transport_failed before initdb completed. The controller sent
one owned SIGINT stop with Docker t=-1; its 30-second client deadline yielded NativeUnknown.
The controller exited 2/BLOCKED and did not retry. Real logs show PostgreSQL 18.6 initialization
and the final server starting after the stop request. Read-only reconciliation confirms the
new primary remains RUNNING; temporary-server shutdown logs are not final shutdown evidence.
Historical container/volume/Oracle projections are preserved. Whole-lab preservation additionally
fails on the own network's dynamic Status.IPAM counters; no guard was weakened. The new monitor
and successful authenticated SQL were not reached. Original HOLD/expired permit remain; a new
failed-attempt HOLD/reservation/permit and all data are retained. No source fix, second signal,
reset, cleanup, backup, restore, Gate 4 or Git publication occurred. The
[operational report](archive/phase3/phase3b-gate3-stage-c-report.md) records the live-running blocker and the
need for a separately approved exact-ID shutdown reconciliation before further work.

## 2026-10-29 UTC — Post-Recovery B bootstrap preparation

Authenticated the real B resolution and post-retirement inventory on Fase_3 at
d8bbcdc595f66dee9abb7ca2c38e13a654df8444, preserving pending changes. Added a narrow
--post-recovery-b path with a signed historical resolution chain, versioned exclusive
permit/reservation, current plan/source/native binding and pre-create/start revalidation.
The original HOLD/expired permit, Compose lock, worker and image remain unchanged.
No global hold exception or environment bypass was introduced. All future mutations still
require independent human permission and a new one-use interactive bootstrap grant.
Added 51 safe cases: 1319 full unit tests passed in 6.21s, zero failed/skipped; focused 293
passed in 3.15s. Corrected a synthetic Labels fixture and auxiliary reader reference while
preserving failed outputs. Ruff/code format pass. Conservative 15 GiB admission and 3 GiB
hard stop remain, with an unreserved 2 GiB bootstrap growth estimate and limited readiness
admission headroom. The [transition report](archive/phase3/phase3b-post-recovery-bootstrap.md) records the
architecture, evidence, future permissions and live uncertainties. No PostgreSQL operation,
new permit, intent, container, volume/network change or Git publication occurred.
The initial private source snapshot already records the externally advanced HEAD
881fb55ab4bb7d11e3fd228e07d9c0f01f38198d. Read-only reconciliation confirmed all 22 prior B
files were committed with their reviewed contents; the new plan uses that actual HEAD.
The single supported post-recovery CLI dry-run passed with no grant/permit/intent or Docker
mutation. Plan 547c6a29867aac17642769e6c42c62b2b3e0cc41029191eae83fb09f9c84aa40 was recomputed
independently; current source/HEAD and preserved resources match. Availability was 16444821504
bytes, only 338694144 bytes above 15 GiB. Future initialization/readiness may hold on capacity;
this preparation does not reserve storage or prove live bootstrap.

## 2026-10-29 UTC — Recovery B retirement observed

After exact operator retirement authorization, fresh read-only preflight/dry-run passed on
Fase_3 at d8bbcdc595f66dee9abb7ca2c38e13a654df8444. Reviewed pending source and evidence
remained unchanged through execution. The operator personally supplied the official fresh
TTY challenge response; it was relayed verbatim. One exact non-forced/no-volume DELETE
returned HTTP 204; the controller exited 0 with REMOVED_CONFIRMED/bootstrap_authorized=false.
Independent read-only HMAC/native verification passed: only the never-started target is absent,
three protected laboratories remain stopped and all eight volumes/networks and five images
are preserved. Four enrolled volumes remain zero bytes. Original HOLD/expired permit remain
intact; separate durable intent and signed resolution block replay and authorize no bootstrap.
Post-verification availability was 16521093120 bytes. No new source/tests, PostgreSQL startup,
SQL, pgBackRest, signal, cleanup or Git publication occurred. The
[retirement report](archive/phase3/phase3b-recovery-b-execution.md) records evidence and the next separate gate.

## 2026-10-29 UTC — Recovery B reboot reconciliation

Started clean on Fase_3 at d8bbcdc595f66dee9abb7ca2c38e13a654df8444. Integrated the existing
strict default-bridge provenance validator into Recovery B, preserving its authenticated
historical inventory and all retirement/bootstrap authorization barriers. Fresh host journal,
boot/invocation and docker0 observations now support only Id/Created recreation; all other
inventory changes still fail closed. Reconciliation is plan-bound and never execution authority.
Added 36 synthetic regressions; focused 110 and complete 1268 unit tests passed, zero failed/
skipped. Ruff lint and 74 code files pass format; the broader format diagnostic for existing
historical Markdown is retained without changing those documents. The
[correction report](archive/phase3/phase3b-recovery-b-reboot.md) records evidence and remaining boundaries.
The single live dry-run returned READY FOR CONTROLLED RECOVERY B, exit 0, with authenticated
bridge reconciliation and bootstrap_authorized=false. Its new plan hash is recorded in the
report; protected metadata, original HOLD, expired permit and four zero-byte volumes match.
Final recorded availability: 16526155776 bytes. A private recorder filename collision after
preflight PASS was retained separately; no operation or guard was retried to conceal it.
No DELETE, startup, credential/volume change, PostgreSQL operation or Git publication occurred.

## 2026-10-27 UTC — Phase 3B Gate 1 image build

Started clean on Fase_3 at cd1d940a49253f7431e406aa5958edcd8dab0eab. Verified protected
stopped resources and signed PGDG package provenance. Admitted one build with a seven-file
context and 3 GiB peak allowance separate from the full 15 GiB future lab budget. The unchanged
Dockerfile built successfully in 8.00s, exit 0. Image index ID is
sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a.
Seven ephemeral read-only, offline, UID-999 probes confirmed PostgreSQL 18.6, pgBackRest 2.60.0,
package/configuration hashes and dependencies. Read-only tmpfs masked the inherited VOLUME;
no Docker volume/network or operational database was created. All probe containers are gone;
original resources and historical evidence remain unchanged. Final measured space is about
18.29 GiB. The new complete safe run passed 923 tests, zero failed/skipped, in 1.51s. Runtime
locks remain active. The [Gate 1 report](archive/phase3/phase3b-gate1-report.md) records evidence, limits and
the next independent review; no backup, restore, SQL, startup or Git publication is authorized.

## 2026-10-27 UTC — Read-only Phase 3 runtime preparation

Started clean on Fase_3 at f8f4598c5a4090ea74497b2271a33c8b57aca2ea. Added fresh identity
inspection, future read-only primary identity, owned-child supervision and byte-based capacity
assessment without unlocking runtime. Static Compose/configuration preflight includes negative
mutations. Native read-only inspection established that stopped endpoints disappear from
network inspect; the recovery fixture and guard reflect that behavior. The final complete suite
passed 925 cases (234 new), no skips/failures, in 2.85s. Lint and 62-file Python format pass.
Broad formatting flags embedded code in three immutable historical captures, left unchanged.
Initial lint/import/line checks and denied read-only socket/netlink checks are retained in
private evidence. Workspace/Docker/containerd share a device with about 12.52 GiB available;
the default 15 GiB admission is blocked. Minimal selection is never automatic. Existing
source/configuration/evidence and protected stopped resources are preserved. No SQL, image
build, resource creation, backup/restore, credentials change or Git publication occurred.
The [report](archive/phase3/phase3b-runtime-preparation.md) defines remaining implementation/authorization
gates. Stop for independent external review; all real recovery remains NOT VERIFIED.

## Phase 3A — A3-01 through A3-05 remediation

Starting at bb9bbac6f15192e90d7a3c1e45b64488873a1e38 on Fase_3, corrected blocking FIFO
credential validation, repository selection, double-consumed probe arguments, final PGDATA
modes and timeline bounds. Added 96 safe regressions; the complete suite passed 689 cases
in 2.36s. Ruff passed with 54 files formatted. Initial import ordering was corrected before
validation. New evidence is separate from historical 3A captures. Local main, all execution
locks and Phase 1/2 behavior are preserved. No Git staging/publication or database/Docker
mutation occurred. The [remediation report](archive/phase3/phase3a-remediation.md) records the 15 GiB
conservative and 10 GiB proposed minimal capacity scenarios; runtime remains blocked for
external review and separate authorization.

## 2026-10-26 — Phase 3A backup and PITR foundations

Verified merged PR #1 at 4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f and created local
Fase_3 without modifying main. Read-only preflight found stopped protected labs and limited
disk capacity. Prepared isolated Compose/image/configuration, backup/restore command plans,
strict observation/path/credential guards, target semantics and RPO/RTO calculations.
Python execution and Compose startup remain locked for external review. Added 180 safe
cases; the complete 593-case unit suite passed. Initial Ruff import/format failures were
corrected with full outputs retained. No dependency/database/container mutation, Git
staging, commit or publication occurred. See the [engineering report](archive/phase3/phase3a-report.md)
and [architecture/procedure](phase3-architecture.md) for decisions and unverified gates.

## 2026-10-24 UTC (2026-10-23 America/Mexico_City)

1. Requirements baseline SHA-256, retained in the unchanged local archive:
   `11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615`.
   Public requirements are consolidated in the [technical specification](technical-specification.md).
2. Audited Arch Linux, Bash, kernel, Python, venv/ensurepip, Docker/Compose, Git,
   optional psql and execution-tool versions. Docker/socket and netlink access initially failed
   in the sandbox; read-only checks outside it confirmed daemon accessibility.
   Existing unrelated containers were already stopped; no lab name, volume or 55432 conflict existed.
3. Global pip and host psql were missing. Python's ensurepip supplied pip 26.2.1 in a new
   local venv. Container psql was available. No pacman, systemd or group change was needed.
4. PyPI was blocked by the sandbox domain list. A scoped download retrieved
   fixed official wheels. Inspected metadata, archive paths and install entry points,
   generated a SHA-256 lock, then installed offline in `.venv` without source installers.
5. Checked the official PostgreSQL 18 Dockerfile and registry manifest; downloaded
   postgres:18.6-bookworm and recorded its actual digest, architecture, PGDATA and volume.
6. Implemented only Phase 1: restricted app role, NOLOGIN object owner, schema, fixed seed,
   exact cent balances, atomic transfer with ordered row locks and UUID serialization,
   matched ledger, integrity audit, CLI and isolated tests.
7. Initial lint found import-order and long-line issues. These were corrected; no lint
   failures were treated as passes. Initial unit suite: 42 passed.
8. PostgreSQL initialized and became healthy, but the first integration attempt had 26
   connection errors. On this Docker version the internal bridge suppressed publication
   of the configured host port. Replaced it with a dedicated standard bridge and kept
   the explicit 127.0.0.1 binding. Project-scoped graceful down/up preserved the volume.
9. The failed driver's pytest traceback exposed a password fragment. Sanitized the retained
   log, rotated the application password via local authenticated psql without displaying
   it, and atomically replaced the private .env. Added sanitized connection exceptions
   and a regression test; no unredacted diagnostic is in deliverable evidence.
10. Corrected intermediate suites: 43 unit tests passed; 27 integration tests passed,
    including graceful shutdown/start with unchanged complete snapshots and cluster ID.
11. Demo seeded the application database and committed/replayed UUID
    `11111111-1111-4111-8111-111111111111`. Exact total: 1000000 cents. Integrity was healthy.
12. Extended verification for explicit PostgreSQL lock waits, wrong-resource guard refusal,
    monetary boundary checks and SQLSTATE 23/40 commit rejections. No crash, WAL inspection
    scenario, backup, replication or future-phase resource was added.
13. Git checks inside and outside the sandbox both confirmed no valid repository. No init,
    index mutation, commit or remote was created. Diff/index checks remain unavailable;
    the file inventory and unchanged specification hash provide filesystem evidence.
14. Final expanded suites actually executed: 53 unit tests passed (0.16s), 28 integration
    tests passed (11.92s), zero failures and zero skips. TX-01–TX-05 passed. The explicit
    row-lock wait was observed; all test data survived normal shutdown/start unchanged.
15. Read-only final runtime inspection confirmed PGDATA, SCRAM and durable defaults
    (`fsync=on`, `synchronous_commit=on`, `full_page_writes=on`). The app connection used
    dbresilience_app. Application demo UUID and original confirmation timestamp survived
    the same restart. Wrote raw runtime, application persistence and server shutdown logs.
16. Completed English technical documentation and command inventory, final lint/shell
    checks, filesystem secret scan and unchanged master-spec verification. Left the lab
    healthy with its volume retained. Git index/diff verification was unavailable at this
    initial execution checkpoint because the directory was not yet a valid repository.

## 2026-10-24 UTC — Independent audit corrections (Phase 1 only)

1. Retained the requirements baseline hash and recorded a filesystem baseline. Git metadata
   was invalid at this historical checkpoint; no repository initialization occurred here.
2. Kept READ COMMITTED, UUID advisory locking and ordered account locks unchanged.
   Replaced broad class-40 COMMIT classification with known aborts (class 23, 40001,
   40P01); all other driver failures remain uncertain, including 40003 and 08007.
3. Restricted interrupt handling to KeyboardInterrupt during the COMMIT attempt. Added
   original UUID to uncertain CLI output, preserved pre-COMMIT interrupt propagation and
   SystemExit behavior. Added a clearly labeled in-memory ACK-loss/replay regression.
4. Moved restart opt-out to a skip marker before fixtures and added a subprocess regression
   that forbids database fixture setup. Strengthened fixture checks for actual role/endpoint.
5. Changed healthcheck to loopback TCP port 5432. Added observed-blocker concurrency cases
   and independent temporary-table integrity states; removed persistent ledger corruption.
6. Initial new unit suite passed 63 cases; Ruff passed. The first read-only runtime preflight
   failed on sandbox Docker access. An external-sandbox retry verified both DBs,
   roles, volume and current snapshots. This was an environment failure, not a test pass.
7. Inspected installed dependency metadata: only Python 3.14 is available; psycopg requires
   typing-extensions below 3.13. Kept pinned versions, clarified the lock's scope and selected
   python3.14 in the quickstart. Offline hash-locked dry-run and pip check passed; no packages
   were installed or upgraded. Pip's unavailable external cache warning required no change.
8. Before test-table resets and graceful container replacement/restart, the opted-out
   restart test was skipped with both database snapshots and container unchanged.
   Applied the TCP healthcheck by graceful stop/Compose recreation
   using the same existing volume; both database snapshots and cluster identity survived.
9. Final unit suite passed 63 cases in 0.71s. Complete integration passed 42 cases in 18.72s,
   including five observed-contention cases, independent integrity violations and normal
   stop/start. Zero failures/skips in the complete suites; the separate opt-out check had
   one intentional skip and is not counted as a pass.
10. Final read-only verification showed application data unchanged, both integrity reports
    healthy, loopback-only publication, TCP healthcheck active and durable defaults on.
    Test rows were replaced only in the verified test database. No database/volume was
    recreated or deleted.
11. Preserved original evidence and added corrective command/output artifacts, filesystem
    diff and report. The original requirements baseline remained unchanged. Python 3.12/3.13
    execution and hash locks remained unverified. No later-phase work was included.

## 2026-10-24 UTC — Final Phase 1 fresh reproducibility validation

1. Inventoried the fixed Compose/default project and volume, SQL marker, generator, test
   restart and legacy commands.
   Created a filesystem baseline; no Git operation modified metadata. The first original-lab
   snapshot attempt failed closed on sandbox Docker access; external read-only access worked.
2. Added private-file selection via DBR_ENV_FILE, validated DBR_PROJECT with the existing
   default, derived volume names and consistent Compose commands. Added volume-label checks;
   parameterized fresh SQL project markers without changing existing stored metadata.
3. Added generator options for independent private configuration, project and port, retaining
   exclusive creation and permissions. Added negative identity tests and a guarded fresh
   validator. Initial lint found one unused sys import; removed it, preserved the failure log,
   and reran lint successfully. Existing dependency versions and transfer logic were unchanged.
4. Generated `.local/fresh-phase1/.env` with independent credentials/marker and mode 0600.
   Verified project/container/volume/network absence, port 55433 availability, pinned local
   image and exact rendered endpoint/mount/environment configuration before starting.
5. Created only `dbresilience_fresh_phase1_20261024` resources. Fresh volume initialized
   PostgreSQL 18.6 successfully, TCP health passed, roles and new cluster ID were verified.
   Empty tables seeded ten accounts; repeated seed inserted zero. The 12345-cent transfer
   confirmed and replayed once; insufficient funds rejected with no snapshot changes.
6. The validator normally stopped/started only the new container and preserved full snapshots.
   New cluster ID 7700126836146188331 differs from original 7700042295218901035. Original
   container ID, start time, restart count and both database snapshots remained unchanged.
7. Shared connection/safety configuration changed, justifying rerunning affected suites:
   88 unit cases passed in 0.65s and all 42 integration cases passed in 19.30s on the new
   test database, including its own normal restart. Zero failures/skips in these suites.
   The new application snapshot was unchanged by integration; its integrity remained OK.
8. Attempted resource reuse as a negative preflight; it correctly failed before startup.
   Fresh application/admin passwords could not authenticate to the original endpoint; a
   mismatched project marker was rejected on the new endpoint. Recorded final runtime,
   role/port/volume/health checks and full command outputs without exposing credentials.
9. Documented clean bootstrap and retained both labs/volumes. Python 3.14.8 remains the
   only measured runtime; 3.12/3.13 and a clean-host Python install are not claimed. Git
   metadata was still invalid at this historical checkpoint.
   No Phase 2 functionality, crash injection, cleanup, push or deployment was performed.

## 2026-10-24 — Local Git and first-commit privacy resolution

1. Local Git was initialized on main after independent checks confirmed the supplied .git
   was empty and no valid parent repository existed. No file was staged or committed and
   no remote was configured. The existing directory was retained.
2. Reviewed all 149 first-commit candidates and each of 41 flagged files individually.
   Kept the master specification unchanged; resolved 38 historical captures through labeled
   public derivatives and updated two current Git-status documents. Two additional command
   registries needed derivatives to retain valid public output references.
3. Preserved all original inputs byte-for-byte under .local/privacy-review and retained
   ignored local copies at their former paths. Removed personal checkout/home paths and
   unrelated workload/port identifiers only in separate public derivatives. Kept timestamps,
   test results, versions, failures and synthetic transaction observations unchanged.
4. Reconstructed and verified intended private historical snapshots for the three original
   manifests (55, 82 and 148 files). Added distinct derivative/current-public manifests and
   provenance; historical hash lists were not silently regenerated.
5. Kept all six duplicate groups for traceability; optional lint/format consolidation is a
   possible later change; no original evidence was deleted. Updated
   public evidence links; source, SQL, scripts, tests, credentials and Docker resources
   were not changed. No 130-test rerun was needed for documentation-only changes.
6. Author metadata was reviewed without publishing private identity values. License selection
   remained undecided. No Phase 2 functionality was introduced.

## 2026-10-24 — Final Phase 1 pre-commit checkpoint

1. Revalidated the original 157 staged files against the approved selection and blobs.
   Added `.gitattributes` with 15 exact-path `whitespace=-blank-at-eol` exceptions, preserving
   all 296 historical trailing-space occurrences. The cached whitespace check then exited 0.
2. The confirmed author identity was configured only in the local repository.
   Global Git settings were preserved. Updated current Git-state documentation and its
   checksum entries; executable code, SQL, tests, original/sanitized evidence and credentials
   were not changed. The intended index is 157 reviewed paths plus `.gitattributes`.
3. The 88 unit and 42 integration passes remain execution evidence from the earlier runs;
   no test rerun or Docker/PostgreSQL operation is required for this attributes/doc change.
   This checkpoint preceded the initial commit and remote setup recorded below.

## 2026-10-24 — Phase 1 source-control closure

1. Created the initial local commit `0aedb1d434a8baf758afb3ae978f1eb03b1b8128` on `main`.
   Its 158 paths, modes and blob IDs matched the reviewed index; the working tree was clean.
2. Created the private `Alexisvop/DBResilience` repository, verified ownership and empty state,
   and configured HTTPS origin. The first push established `main` tracking `origin/main`.
3. Git and GitHub verification matched the expected commit and all 158 remote files, with
   zero ahead/behind commits and a clean local tree. No extra branch/commit, visibility
   change, database operation or deployment accompanied the push.

## 2026-10-24 — Technical documentation consolidation

1. Consolidated the five-phase technical requirements, acceptance criteria and safety rules
   into the public technical specification. The original requirements and two superseded
   workflow reviews remain unchanged locally and are excluded from the current tracked tree.
2. Removed conversational follow-up text from engineering documents while retaining dated
   decisions, failed attempts, corrections, measurements, limitations and evidence links.
3. Kept experimental captures, the 40 sanitized derivatives, provenance and historical
   manifests unchanged. Updated only the current public checksum manifest and navigation.
   No application, SQL, infrastructure, test or dependency behavior changed; no tests or
   Docker/database operations were rerun for this documentation-only cleanup.

## 2026-10-25 UTC — Phase 2 WAL and crash consistency

1. Verified the existing documentation cleanup commit
   `a390c8da9a31dd3f1871b637493d6f59d1545195` on synchronized `main`; no duplicate commit
   or push was created. Read the five-phase technical specification and retained original
   in full. Reviewed Phase 1 transaction, schema, guards, tests and PostgreSQL 18 documentation.
2. Both protected Phase 1 containers were already stopped normally. The attempted read-only
   SQL baseline therefore could not connect. Preserved them stopped; captured exact container
   state, IDs, timestamps, mounts and volume metadata instead. No new SQL before/after data
   comparison is claimed for those databases.
3. Added explicit phase configuration with Phase 1 defaults preserved and one reserved
   Phase 2 identity. Reused the financial schema/transaction implementation unchanged; only
   the new cluster's metadata is changed to phase 2 during empty-volume initialization.
4. Added a separate Compose file, independent credentials, port 55434, named volume and
   experiment labels. Checked resource absence, pinned image, loopback port, available memory
   and Docker-storage space. Bootstrap created only the new target and enrolled immutable
   container/cluster identity. PostgreSQL/pg_waldump report 18.6; seed/integrity succeeded.
5. Added read-only WAL/settings/checkpoint JSON inspection and append-only run evidence.
   Negative tests cover dangerous targets, changed identity, ambiguous Docker state, unsafe
   mounts/options, explicit opt-in, early skip, missing WAL configuration and reference-model
   violations. No dependency installation/upgrade or forced CHECKPOINT was needed.
6. The first 126 unit cases passed. Initial Ruff checks found formatting, unused-variable
   and strict-zip issues; corrected them and retained outputs. The final expanded unit run
   passed 151 cases, with seven separately gated cases skipped in that invocation.
7. All 42 Phase 1 integration regressions passed on the new cluster's verified
   `dbresilience_test`, including normal shutdown/restart. A prematurely started WAL command
   overlapped this restart and was refused before the scenario; retained its nonzero output.
   Subsequent database work was sequential. Narrowed inspection error handling so identity
   failures retain their diagnostic instead of being mislabeled malformed Docker output.
8. WAL-01, CR-01 and CR-03 each passed once manually and once in the three-case integration
   group. CR-01 proved uncommitted writes/server transaction state before graceful and abrupt
   owned-client exits. CR-03 lost delivery to the supervising caller after driver ACK, then
   reconciled the original UUID; real server-to-driver ACK loss was not reproduced.
9. Dry-run verified the exact experimental target, ten accounts, ten committed transfers,
   total 1000000 cents and all durability settings on. Four target-specific SIGKILL/recovery
   cycles were separately authorized and executed: two CR-02 and two bounded load runs.
   All four tests passed in 31.69s; no additional kill was performed.
10. Each load run used two workers and seed 20261024: twenty acknowledged transfers, two
    proven open transactions before COMMIT, two client-classified unknown outcomes after
    server termination. Recovery exactly matched the acknowledged snapshot. Reconciliation
    reused both original UUIDs and replay verified no duplicate debit. Logs recorded redo
    recovery; container, cluster and volume identities stayed constant across all four cycles.
11. Final application state: ten accounts, sixty transfers, 120 ledger entries, total
    1000000 cents and zero negative/unreconciled accounts or unbalanced transfers. Read-only
    preservation checks found protected container/volume metadata and 124 Phase 1 files
    unchanged. The original master specification hash also remained unchanged.
12. Final Ruff/format checks passed; no configured secret/prefix was found in deliverable
    files. Retained failed attempts and all historical captures, and documented provenance,
    scenario limits, commands and reproduction. Phase 2 source remains uncommitted and
    unstaged for external review. No backup, PITR, replication, failover or later-phase code
    was added. Python 3.12/3.13 and physical power-loss behavior remain unverified.


## 2026-10-25 UTC — Phase 2 audit corrections

1. Verified clean `Fase_2` at `e5bd1d8761d94fc5ab32dd6fd7f03bcc5a93a8a8`, equal to its
   remote-tracking reference. Recorded all 335 baseline file hashes before edits; protected
   `main` remained at `a390c8da9a31dd3f1871b637493d6f59d1545195`.
2. Replaced unknown-scenario fallthrough with an explicit imported-function allowlist and
   complete destructive authorization checks. Added startup validation of the entire resolved
   Compose model, then passed that validated snapshot on stdin instead of rereading the file.
3. Added descriptor-based no-follow private path creation with ownership/permission checks,
   pinned parent bindings and exclusive mode-0600 files. Synthetic tests cover path replacement
   and symlink attacks without touching real private configuration or PostgreSQL storage.
4. Changed evidence publication to prepare/verify summary and hashes before the atomic final
   result. Preserved original execution errors, single-attempt finalization, incomplete-run
   diagnostics and already published evidence. Added a distinct diagnostic for temporary-file
   cleanup failure after a complete result was already published.
5. Introduced monotonic remaining-time budgets for supported waits, bounded JSON IPC and
   explicitly owned Popen clients. Cleanup is bounded, identity-checked and cannot silently
   permit success when incomplete. The original Phase 1 transfer code and connector defaults
   are unchanged; only scoped Phase 2 connections use the nonblocking driver wait adapter.
6. Added schema-version-2 outcome fields separating client classification, supervisor ACK
   knowledge, COMMIT transmission and reconciled SQL effect. CR-03 no longer labels the
   informed supervisor uncertain. Historical schema-version-1 evidence remains unchanged.
7. Added structured public argv/output redaction while retaining exact argv and raw output
   privately. Covered synthetic flags, DSNs, environment assignments, tokens and private paths.
8. Existing 151 unit cases passed. Expanded tests initially exposed timeout conversion and
   fixture problems; retained failed outputs. A local socket send was denied by the sandbox,
   so final IPC protocol checks use in-memory fakes. Subsequent publication-edge tests exposed
   and corrected the remaining cleanup diagnostic. No failed attempt was reclassified green.
9. Pre-closure safe suite passed 316 cases in 1.68s: previous 151 plus 165 corrective
   regressions. Ruff, 43-file format validation and shell syntax passed. No new live PostgreSQL,
   Docker, client signal or destructive integration execution occurred. The corrected real
   runtime and fresh startup remain unverified and require separately authorized validation.
10. Preserved 288 protected baseline paths, all old experiment/capture hashes and the original
    specifications. Updated affected documentation and a focused corrective report with
    distinct historical/current verification boundaries. Changes remain unstaged/uncommitted
    on `Fase_2`; no merge, push, cleanup or later-phase development was performed.

11. Final closure inspection found two unbounded Git metadata calls. Routed them through
    the budgeted runner and replaced subprocess.run timeout cleanup with owned Popen cleanup
    capped at two seconds, without draining descendant-held pipes indefinitely. Four added
    regressions passed; final total is 320 (151 prior + 169 corrective), in 1.68s.

## 2026-10-25 UTC — Runtime regression harness preparation only

Prepared a standalone, explicitly gated harness for native query timeout/connection closure,
real empty IPC receive and cleanup of one finite owned Python helper. It reuses the existing
runtime and target guards; no production transaction, connection, IPC or cleanup code changed.
The helper has no database credentials or SQL/Docker code, a fixed command and a 12-second
self-exit watchdog. Its future cleanup test permits signals only to its newly created Popen.

Added 26 isolated preparation regressions and extended the unit guard to reject real helper
launches. The first safe unit invocation reported 345 passed and one failure: the fake client
fixture lacked its original process binding. Corrected that fixture; the complete final unit
suite actually passed 346 cases in 0.88s with no failures/skips. Ruff passed and format checking
reported 45 files already formatted. Failed and final outputs remain in private preparation
evidence under ignored `.local/phase2-runtime-validation/`.

The real harness was not executed. No real socket, child cleanup, Docker or PostgreSQL check
was performed during preparation. Execution, including SIGKILL of the helper only, requires
external review and separate approval; PostgreSQL signals/restarts remain outside this scope.

## 2026-10-25 UTC — Runtime harness audit corrections (static/unit only)

1. Preserved the seven pre-correction files privately and verified `Fase_2` at
   `33c82f4abbbac6bd5bffe10b40fa65adfaf3ed76`; protected main remained unchanged.
2. Inspected installed psycopg 3.3.6: its wait interfaces define `_WaitTimeout`. The harness
   now accepts only that pinned type or the actual project's traceable deadline conversion.
   Generic driver failures and server cancellation no longer prove client timeout.
3. Added monotonic measurement records and small explicit scheduling allowances: 25ms SQL,
   10ms IPC, 50ms cleanup. Late results become inconclusive; successful late queries do not
   become timeout passes. Original exception chains and sanitized diagnostics are retained.
4. Revalidated every SQL session before workload, including snapshots and backend observers.
   Administrative identity is checked on its connection; application backends are witnessed
   by a verified administrative connection without adding application privileges. Backend
   PID, start time and database OID distinguish the original session from PID reuse.
5. Kept all existing signal implementations. Added original-Popen/argv binding checks and
   documented timeout cleanup of owned Docker/Git CLI subprocesses as well as the helper.
   An unrelated process reference is never cleaned up; fallback waits only on the original
   helper. No new executable signal path was introduced.
6. Replayed nine targeted tests against the preserved old source using mocked connections,
   clocks and processes. All nine failed semantically (DID NOT RAISE); no real resource was
   contacted. An intermediate corrected safe suite passed 384 cases, including 38 new cases.
7. Updated only applicable testing/safety limitations. The real harness, forced SQL/IPC
   timeout and helper escalation remain NOT RUN pending external review and explicit approval.
   No Docker/PostgreSQL access, real signals, staging, commit, push or later-phase work occurred.

8. Confirmed the installed C waiter contract in an isolated unit case with a finite fake
   generator, ignored fd=-1 and timeout=0: `_WaitTimeout` was raised without a valid I/O
   resource. Added that regression; the full safe suite passed 385 in 1.95s, then the
   final structured-diagnostic confirmation passed 385 in 1.83s (346 previous + 39 added). The nine original-defect cases passed on corrected code.
   Ruff passed and format validation reported 45 files already formatted.

## 2026-10-26 UTC — Authorized post-reboot runtime validation

1. Verified clean Fase_2 at 52e7cf985fda7a1da9737cce721743adbd25d98b, equal to its
   tracking reference; protected main retained a390c8da9a31dd3f1871b637493d6f59d1545195.
   CPython 3.14.8/psycopg 3.3.6 and pinned dependencies were intact. Docker 29.9.2 was
   already active; no service, group, boot-enable or package change was needed.
2. Existing enrolled PostgreSQL container was exited (0). Static container/mount/image/
   port/volume identities matched Gate B. Verified old Gate A/B/preparation/correction
   manifests and absence of any earlier runtime-probes invocation. Protected labs stayed stopped.
3. Obtained new approval for the full enrolled container ID, then executed only docker start.
   Authenticated PostgreSQL 18.6 became healthy with the same cluster and durability settings.
   Canonical application/test snapshots matched Gate B exactly before any probe.
4. Executed the reviewed harness once, without changing its target/guards/budgets. Run
   runtime-probes-76e4d80bdb6144608a8395231cd4697a passed with exit 0 in 7.347196711s
   supervisor wall time. SQL/IPC/helper stages took 0.2504850909990637/0.1004808840007172/
   3.0083189619999757s. Native psycopg raised _WaitTimeout; original backend PID/start
   disappeared after connection closure. The owned helper was reaped with exit -9.
5. Verified all five raw artifact hashes, source hashes and final-result publication order.
   Before/after database snapshots remained byte-identical and financially reconciled;
   container/postmaster start times and full volume identity were unchanged during the probe.
   No server fault/restart, financial mutation or orphaned client occurred. Protected resource
   metadata was identical; no protected SQL was contacted. Event retention limits remain explicit.
6. New safe unit suite passed 385 cases in 1.86s, zero failed/skipped. Ruff, 45-file format,
   45 Python AST parses, four Bash syntax checks and pip check passed. Actual Compose renderer
   output passed the strict model in memory; no bootstrap/startup was attempted by that check.
7. Verified ten historical run manifests (100 artifacts), 40 privacy derivatives and both
   historical public manifests at their recorded revisions. Gate B's three runs each retain
   21 source hashes matching current runtime files. Crash results remain pre-correction evidence.
8. Preserved the successful run across a later documentation-session interruption without
   repeating it. Updated only closure documentation and whitelisted public derivatives.
   Assessment: PASS WITH DOCUMENTED LIMITATIONS, pending external review and separate Git
   approval. Latest server-crash path/fresh corrected bootstrap remain unexecuted; no Phase 3.

## 2026-10-26 UTC — Pre-PR audit remediation, safe checks only

1. Verified Fase_2 at 3808f786dd3f790e74ede5bd6e869cf9c7e0ab93 and main at the approved
   a390c8da9a31dd3f1871b637493d6f59d1545195. Tracked files/index were clean; a pre-existing
   untracked local session document was retained and excluded from publication candidates.
2. AUD-01: required the exact bool type in the direct injector before planning or inspection.
   Added malformed-input spies and separate planning/execution/revalidation regressions.
3. AUD-02: retained CR-LOAD code and every experimental record. Marked sustained arrival and
   COMMIT activity at failure, current crash recovery and clean corrected bootstrap as
   NOT VERIFIED. Added a non-executed sustained-load design with separate authorization gates.
4. AUD-03: anchored the original protected file selection to the immutable Phase 1 commit;
   rejected missing, replaced, changed or unavailable files without a HEAD fallback. Made the
   verifier import-safe and checked files before infrastructure access. Added 17 mocked cases.
5. AUD-04: separated the published closure commit, original runtime execution revision and
   current uncommitted remediation state. Historical dates, counts and capture bytes remain.
6. AUD-05: preserved all terminal captures and old manifests. Added exact-path/category
   exceptions for 32 trailing-space lines and seven final blank lines. Source/SQL/test and
   ordinary-document whitespace rules are unchanged; the complete branch/pending diffs pass.
7. The first safe unit suite passed 413 cases. Ruff initially found three long lines in two
   edited Python files; formatting-only corrections resolved them. Final verification passed
   413 in 1.94s, zero failures/errors/skips, including 28 new cases; Ruff, 46-file format/AST
   checks and four Bash syntax checks passed. These are safe checks, not new crash evidence.
8. Retained private raw/intermediate outputs and published scoped verification derivatives
   with a new current manifest; historical manifests keep their original snapshot meaning.
   No live verifier, PostgreSQL/Docker operation, runtime harness, reset, signal experiment,
   dependency installation, Git publication or Phase 3 implementation was performed.
   See [audit remediation](phase2-audit-remediation.md) for acceptance and proposed paths.

## 2026-10-27 — Phase 3B provisioning preparation, before Gate 2

Starting Fase_3 HEAD b7e14bf1aa451d73be79fe2f63c910d965121110 with a clean index/worktree.
Reverified the Gate 1 image content ID and historical artifact hashes without rebuilding.
Native local read-only discovery confirmed the three protected labs remain exited; their
metadata, four existing volumes including Oracle, seven networks and five image identities
match Gate 1. Docker was already active. Conservative admission passed at 19147554816 bytes
available on the shared filesystem; no capacity reservation or 10 GiB fallback.

Implemented a narrow Gate 2 controller: exact native volume/network requests, descriptor-safe
private credential provisioning, one-use current-plan authorization, bounded socket deadlines,
unknown-result holds and exclusive private enrollment receipts. The default live dry-run
passed. Neither Docker POST nor real credential provisioning ran. PostgreSQL startup and
pgBackRest remain locked. Mount/inode/permission preparation belongs to the next reviewed
worker; it is not claimed by Docker metadata inspection.

The complete newly executed safe suite passed 1009 tests in 2.66 seconds (923 baseline plus
86 new cases), no failures/skips. Intermediate evidence-name and new-fixture import failures
were fixed and their outputs retained. A read-only incomplete Compose model was refused;
static rendering with all profiles passed, without service activation. Current findings,
scope and evidence are in [the provisioning report](archive/phase3/phase3b-provisioning.md). Gate 2 human
approval, all PostgreSQL operations, BK-01 backup/restore and measured RPO/RTO remain pending.
No Git staging/commit/publication or Phase 4/5 work.


## 2026-10-27 UTC — Gate 2 isolated provisioning

Executed Gate 2 once after explicit resource-specific authorization. Four new local volumes
and the Phase 3 bridge were enrolled; no container or PostgreSQL instance was created.
Added fixed 172.30.3.0/24 IPAM/gateway and overlap checks against native Docker allocations
and bounded read-only host observations. The existing image and protected baseline matched.
Conservative admission passed at 19134709760 available bytes; independent post-audit space
was 19134300160 bytes. This shared-filesystem delta includes evidence/other host activity.

Created independent private admin/observer/application/signing secrets with 0600 files and
0700 directory, verified pairwise/legacy independence, Git exclusion and receipt HMAC.
Actual Docker metadata confirms exactly four unused 0B volumes and one empty bridge;
three protected containers, previous volumes/networks/images remain unchanged in inspected
metadata. No financial contents were read. Real worker mount ownership/PGDATA initialization
remain unverified and require a separately reviewed Gate 3 mechanism and startup permission.

New complete safe runs passed 1023 tests before (3.23s) and after (3.32s), zero failures/skips;
Ruff/format pass. Fourteen new IPAM regressions supplement the previous 1009 cases.
An auxiliary terminal-log prefix parser failed during result recording; it was corrected
without repeating any provisioning operation. Original diagnostics/outputs are retained.
See the [Gate 2 report](archive/phase3/phase3b-gate2-report.md) and evidence for actual identities, capacity,
checks and limitations. Stop at Gate 2; no startup, stanza/check/WAL, backup/restore, cleanup,
Phase 4/5 or Git publication. Phase 3B and BK-01 remain incomplete.


## 2026-10-28 UTC — Gate 3 reboot preflight held

Docker was already active. Enrolled Gate 2 resources, credentials/HMAC, protected containers,
volumes and images matched the previous inventory. The default Docker bridge ID/creation
changed after reboot; strict preservation refused it. No baseline replacement or guard
weakening was performed. Capacity remained above 15 GiB; new safe units passed 1025 cases
in 1.72s, zero failed/skipped, with Ruff/format passing. No service/resource/database mutation.
See the [reboot preflight](archive/phase3/phase3b-gate3-preflight.md) for evidence and the scoped reconciliation
needed before completing Gate 3 preparation. Startup remains unauthorized and locked.

## 2026-10-28 UTC — Reviewed reboot reconciliation and Gate 3 preparation

Under explicit scoped reconciliation authorization, compared fresh root-peer Docker metadata,
current boot/systemd invocation journal, docker0 address and route with immutable Gate 2
history. Only built-in bridge Id/Created changed, inside the daemon startup interval; all
other metadata matched. Preserved history and recorded a separately hashed current snapshot.
No general guard exception was added. nftables startup cleanup found absent tables; Docker
initialized. Operator ruleset screenshot supports visual rule presence only; no firewall change.

Prepared primary-only one-use bootstrap authorization, reviewed descriptor/mount/permission
worker, official-entrypoint init integration, atomic restricted roles/enrollment, bounded SQL
readiness and finite monitoring. The separate archive gate returns failure and retains WAL
until Gate 4 approval. Default Compose/planner locks are intact. No runtime permit was issued.
New real read-only dry-run and preservation checks passed; full safe units passed 1111 cases
in 2.96s, zero failed/skipped, Ruff/format pass. Earlier fixture/lint attempts remain attributed
separately. Initial native audit observed 18985259008 available bytes, above conservative 15 GiB;
no reservation, reduced profile or cleanup. Three historical labs remain exited/restart 0,
and Oracle volume metadata is unchanged. See [Gate 3 preparation](archive/phase3/phase3b-gate3-preparation.md).

PostgreSQL startup, mounted-volume changes, SQL, pgBackRest stanza/check/archive-push, backups,
restores and measured RPO/RTO remain NOT RUN. Early WAL metrics and permanent monitoring remain
explicit limitations. Stop for external review and independent Gate 3 execution authorization;
no Gate 4, Phase 4/5, Git staging, commit or publication.

## 2026-10-28 UTC — Gate 3 controlled attempt held before start

Under explicit Gate 3 bootstrap/owned clean-shutdown authorization, revalidated daemon,
reviewed bridge recreation, image, signed Gate 2 enrollment, unused zero-byte volumes,
ports and protected baseline. Admission: 18461917184 available bytes, 2800316416 bytes RAM.
Added one-use owned SIGINT shutdown (t=-1, no Docker SIGKILL fallback), bounded log decoding,
native process/CPU/memory observations and initial catalog privilege checks. Full safe units
passed 1127 in 4.70s before execution. The default startup locks remain intact.

Consumed one fresh interactive bootstrap grant. Docker created the exact primary (HTTP 201),
but post-create validation refused omitted ReadOnly=false mount keys. No start request,
entrypoint/initdb, SQL, WAL or shutdown signal ran. Retained container, private permit and
durable HOLD; no normalization change, cleanup or retry. Subsequent native inspection confirms
created/Running=false/PID=0, zero start timestamp, volumes still 0 bytes, ports free and
historical/Oracle resources unchanged in inspected metadata. Post-refusal space: 18438512640.

One synthetic reproducer was added; the complete post-attempt safe suite passed 1128 in 4.88s,
zero failed/skipped, with Ruff/format passing. Initial lint diagnostics remain retained.
See [the Gate 3 report](archive/phase3/phase3b-gate3-report.md). Gate 3 is BLOCKED, not complete; stop for
independent review and a specifically reviewed resumption plan. No Gate 4, backup/restore,
PITR, financial workload, Phase 4/5 or Git publication occurred.

## 2026-10-28 — Gate 3 mount serialization remediation

Started Fase_3 at 92d29cd16727a151336f293b0cea9cdf711d74a6 with clean index/worktree.
Confirmed Moby's optional bool/omitempty representation and actual private captures. Limited
omitted ReadOnly acceptance to approved writable volumes, with exact Boolean/RW checks and
unique complete mount sets. No other runtime/credential/directory guard changed. No resumed
execution, deletion path or HOLD override was added.

Read-only native observations reproduced the old rejection, then validated the corrected
configuration. The retained exact container remains created/PID=0/never-started; all four
volumes remain 0 bytes and historical/Oracle metadata matches the previous snapshot. Original
HOLD hash matches its historical manifest. Permit remains expired/private and its current
before/after hash is unchanged; its original creation hash was not recorded. No authority
was reused. Available space: 18427215872 before and 18416730112 after safe tests/inspection.

The complete safe suite passed 1174 in 5.05s, zero failed/skipped; focused bootstrap 132 in
1.66s, Ruff/format pass. An automatic approval timeout affected only an unstarted read-only
inspection; the allowed single retry succeeded. Source, native, private-control and static
evidence remain separate from historical execution evidence. See [the report](archive/phase3/phase3b-mount-remediation.md).
Documented exact-ID resume versus container-only retirement; recommend retirement/fresh
creation for fewer ownership-model changes, subject to new reviewed resolution controls and
explicit authorization. Neither option was implemented or executed. Gate 3/Phase 3B remain
incomplete. No Docker mutation, SQL, real WAL, backup/restore, signal, Git publication or
Phase 4/5 operation occurred. Stop for external review.

## 2026-10-28 — Recovery B controller prepared without retirement

Preserved pending mount remediation on Fase_3 at 92d29cd16727a151336f293b0cea9cdf711d74a6.
Docker was already active; the exact retained container remains created/PID=0/never-started.
Added a separate recovery-b gate, exact false-flag DELETE transport, pinned historical
control validation, exclusive durable intent, fresh reinspection and signed retirement-only
resolution. Default CLI is read-only. Original HOLD and expired permit were neither changed
nor reused, and existing bootstrap guards remain. No create/start/delete was executed.

Native dry-runs passed before and after qualification; the final plan hash is recorded in
[the B report](archive/phase3/phase3b-recovery-b.md). All four Gate 2 volumes remain 0 bytes; historical and
Oracle metadata matches the held snapshot. Final dry-run capacity: 18389430272 available bytes,
above conservative 15 GiB; no cleanup, reservation or reduced budget. Full safe units passed
1232 in 5.19s, focused B 58 in 0.38s, zero failed/skipped, with Ruff/format passing. Initial
import lint findings were fixed; separate command outcomes/dry-run plans are retained privately.

Retirement requires new exact-ID human approval and one-use interactive grant. Unknown or
partial completion retains its intent and blocks retries. A confirmed signed B resolution
preserves original controls and states bootstrap_authorized=false. New creation/PGDATA/SQL
bootstrap needs a second reviewed authorization. TOCTOU/admin concurrency limits remain.
No retirement, new container/volume/network, PostgreSQL, SQL/WAL, backup/restore/PITR, signal,
Docker restart/configuration, Git publication or Phase 4/5 operation occurred. Stop for review.
