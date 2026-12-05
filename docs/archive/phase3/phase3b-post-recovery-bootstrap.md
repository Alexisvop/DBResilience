# Gate 3 post-recovery bootstrap preparation

Scope: implementation, safe tests and a fresh read-only plan. PostgreSQL creation/start,
PGDATA initialization, SQL, WAL operations, backup/restore and Gate 4 remain **NOT RUN**.
Recovery B is [closed with real HTTP 204 and authenticated absence](phase3b-recovery-b-execution.md).
The [original failed bootstrap](phase3b-gate3-report.md) and all historical evidence are preserved.

## Initial state and trust chain

The first Git read found Fase_3 at d8bbcdc595f66dee9abb7ca2c38e13a654df8444. The immutable
initial working snapshot and subsequent HEAD/origin/Fase_3 are
881fb55ab4bb7d11e3fd228e07d9c0f01f38198d. An external commit incorporated the prior Recovery B
changes; all 22 committed files match the retained reviewed source/document/evidence contents.
No commit or push was executed by this work. Pending changes were retained; the fresh plan
binds the current HEAD. Actual read-only verification authenticated the Recovery B
HMAC, target absence, daemon/default context, approved image and original Gate 2 enrollment.
Three historical laboratories remain exited; all eight volumes/networks and five images
are preserved. All four Phase 3 volumes remain zero-byte and unused. No private credential,
original HOLD, expired permit, repository, Oracle or historical laboratory was modified.

The remaining block was intentional: the legacy bootstrap rejects any HOLD and the occupied
historical bootstrap.permit pathname. The new --post-recovery-b route is a narrowly authenticated
transition, not an ignore/clear/force option. The unchanged legacy reject_existing_hold policy
still refuses the original attempt. An operator JSON/status string or a flag is insufficient.

phase3_transition authenticates the signed B resolution using the enrolled private key, then
checks exact retired ID, HTTP 204, intent/plan/source binding, original HOLD/permit fingerprints,
the completed native HTTP/confirmation records and independently captured post-retirement
inventory. The original B plan is recomputed from its private observation; signed plan/native
hashes authenticate those records. Only the exact removed container may differ from its
pre-retirement inventory. A contradictory, forged or incomplete chain blocks.

Fresh discovery uses the fixed root-peer Docker socket and default context. It accepts the
signed post-retirement inventory unchanged, or the existing strictly proven default-bridge
Id/Created recreation. Custom resources/configuration remain exact; missing journal/boot/
invocation/docker0 provenance blocks. Zero-size/zero-reference checks for all four enrolled
volumes reject nonempty PGDATA and foreign users. Samples older than one second block planning
and pre-mutation checks; native inventory commands remain bounded. These are metadata/size
checks, not live mount or byte-for-byte filesystem verification.

## Versioned permit and authorization lifecycle

The historical .local/phase3/bootstrap.permit and original HOLD retain their path and bytes.
Only a future independently approved run may exclusively create:

- .local/phase3/bootstrap-recovery-b-v1.intent.json: signed reservation/transition receipt;
- .local/phase3/bootstrap-recovery-b-v1.permit: new nonce with a 60-second validity window.

Both remain absent after preparation. Dry-run creates only private observation/plan evidence;
it issues no execution grant, reservation or active permit. Both future files use descriptor-
pinned private directories, exclusive/no-follow creation, mode 0600 and file/directory fsync.
An occupied/symlink pathname blocks; failures preserve artifacts and prohibit automatic retry.

The new host permit binds read-only at the unchanged /run/dbresilience/bootstrap.permit path.
The same worker enforces its five-field contract, expiry, exact PGDATA, inode/mount checks,
empty destinations, credential modes and bootstrap-start marker. The worker, image and default
Compose startup lock are unchanged. No image rebuild is needed or authorized.

A fresh interactive bootstrap grant binds current source hashes/Git HEAD, daemon, image,
full inventory and exact container configuration plus authenticated B/control fingerprints.
Its ordered actions are transition -> permit -> create -> arm-shutdown -> start. The old
grant/permit cannot be reused. After reserving, discovery/source/capacity and control files
are checked again before create, then protected inventory, newly owned mount configuration,
credentials and permissions are checked again before start. Only the new returned container
ID receives the in-memory owned-shutdown grant. Unknown completion holds without retry.

The reservation is not PostgreSQL success or authority for later gates. It records the exact
new plan/source and permit hash, with bootstrap_executed=false at reservation time. Subsequent
actual readiness and clean shutdown must provide their own evidence. Historical HOLD remains
immutable even if a later bootstrap succeeds. Docker/host administrator trust and GET/action
TOCTOU limitations remain explicit.

## Storage planning and operational limits

Original conservative admission remains **15 GiB**. Filesystem hard stop remains **3 GiB**;
WAL/repository/recovery warnings, stop thresholds, sample freshness and growth projections
are unchanged. No minimal profile, quota, cleanup or capacity reservation is selected.

The bootstrap growth allowance is **2 GiB**, an unverified planning estimate within the broader
lab budget, not a hard storage limit or expected measured footprint:

| Component | Planning allowance |
| --- | ---: |
| PGDATA excluding pg_wal | 512 MiB |
| Local pg_wal | 1024 MiB |
| Bounded container logs | 10 MiB |
| Initialization temporary files | 128 MiB |
| Docker metadata/evidence allowance | 118 MiB |
| Additional estimate uncertainty | 256 MiB |
| Total | 2048 MiB |

Admission also requires projected availability after that allowance to exceed 3 GiB. Free
bytes are measured with statvfs/f_bavail, not inferred from tags or receipts. This does not
reserve space or bound WAL. Duration/max_wal_size do not impose a WAL storage ceiling.
The current margin above 15 GiB is limited. Existing readiness checks also require fresh
15 GiB admission, so a future attempt may hold and shut down before reaching the 3 GiB hard
stop. A successful plan does not guarantee successful initialization or enough space for
later backup/recovery; every future stage must remeasure and fail closed on unsafe growth.

The primary remains limited to 512 MiB memory, bounded tmpfs/logs and 128 processes. WAL
measurements before authenticated SQL readiness remain unavailable rather than assumed zero.
No financial workload/tables are added by Gate 3: only the approved synthetic database,
roles and immutable enrollment marker. Shared host/filesystem failure, off-host backup absence,
live permission uncertainty and unverified bootstrap size remain material limitations.

## Tests and safe validation

Fresh complete unit suite: **1319 passed in 6.21s**, zero failed/skipped, exit 0; **51 new
cases**. Focused transition/bootstrap/retirement/reconciliation: **293 passed in 3.15s**.
Ruff lint and code format pass for 76 files. Unit infrastructure denies live Docker/PostgreSQL
operations. All create/start/unknown/cleanup cases use mocks and temporary fixtures.

Coverage includes valid/forged/missing/contradictory receipts, original HOLD/permit immutability,
old grant expiry/consumption, wrong target/daemon/image/volumes/network, authenticated bridge
recreation versus missing proof, source/Git changes, stale samples, nonempty/in-use volumes,
competing/duplicate authorization, changed mounts, low storage, unknown create/start and a
dry-run that never requests a grant or performs a Docker mutation. Existing worker-empty,
permission and owned graceful-shutdown tests continue passing.

The first new fixture lacked native container Labels; 11 focused failures were preserved and
fixed by authenticating complete synthetic metadata, without weakening production checks.
An auxiliary initial reader referenced a missing local copy of its baseline; the original
failed output remains separate and the reference was corrected to the historical artifact.
Initial lint/import/format diagnostics were corrected; complete final validation outputs and
recorded failed checks remain private. No failed real bootstrap attempt occurred in this task.

Syntax, JSON/JSONL, dependencies, local links, scoped secret/path scans, source/evidence
preservation and Git checks are indexed in the [sanitized evidence](../../evidence/phase3b-post-recovery/README.md).
Exact secret/prefix and legacy raw-secret hash scans do not cover encoded forms or all Git history.

## Verified planning result

The supported CLI, without --execute, returned **READY FOR INDEPENDENT GATE 3 BOOTSTRAP
AUTHORIZATION**, exit 0, with dry_run=true, bootstrap_executed=false, recovery_b_verified=true,
original_hold_preserved=true, historical_permit_preserved=true and new_execution_grant_issued=false.
Plan SHA-256: **547c6a29867aac17642769e6c42c62b2b3e0cc41029191eae83fb09f9c84aa40**.
The plan was independently recomputed from private resources/source records and current
HEAD 881fb55ab4bb7d11e3fd228e07d9c0f01f38198d. No prior dry-run hash was execution authority.

The observed image is sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a;
PostgreSQL 18.6/pgBackRest 2.60.0 software verification derives from Gate 1 and identical image
content, not a new binary probe or SQL session. All four original volume identities are valid,
with zero bytes and zero references. Three historical containers, eight volumes, eight networks
and five images match the independent post-retirement snapshot. No new Phase 3 container exists.
Original credentials/HMAC/control fingerprints and new permit/reservation absence were rechecked.

Filesystem availability was **16444821504 bytes**, about **15.32 GiB**. Admission headroom was
**338694144 bytes**, about **323 MiB**. The unreserved 2 GiB forecast leaves **14297337856 bytes**,
above the 3 GiB hard stop; that estimate does not establish successful readiness or operational
backup capacity. The narrow 15 GiB readiness margin remains a specific future abort risk.

## Future independently approved procedure

Review the fresh private plan and public evidence. Default supported planning command:

```bash
.venv/bin/python scripts/phase3_bootstrap.py --post-recovery-b
```

Only after separate explicit Gate 3 authorization, the same route may receive --execute.
It must obtain a new operator-supplied interactive response, revalidate all identities and
capacity, create only the approved primary with the three enrolled writable mounts, and keep
the recovery volume isolated. The official PostgreSQL 18.6 entrypoint initializes only
/var/lib/postgresql/18/docker and creates approved SCRAM roles/database/enrollment.

Actual SQL must verify version/system identifier, data/config paths, identities and privileges,
positive/negative authentication, marker, durability and initial catalog. The observer/app
receive no superuser privilege. Continuous archiving remains held by the independent Gate 4
permit gate: failures must be visible, not treated as archive success. No stanza/check/backup
or WAL-push operation is authorized by bootstrap.

The existing bounded 300-second monitor observes capacity/WAL/archive errors and owned runtime
identity. On completion/failure, only the new validated primary may receive graceful SIGINT
with Docker t=-1 and a bounded client deadline; no SIGKILL escalation, deletion or automatic
retry. Unknown remote completion remains UNKNOWN until independently reconciled. Keep PGDATA,
container, repository, WAL and all evidence. Do not advance to Gate 4 or claim Gate 3 complete
without actual initialization, authenticated readiness and verified orderly shutdown.
