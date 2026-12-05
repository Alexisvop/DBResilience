# Gate 3 Recovery B controller preparation

Current reboot handling is documented in the [reconciliation correction](phase3b-recovery-b-reboot.md).
The measurements and plan below remain historical evidence, not current execution authority.

Status: **READY FOR CONTROLLED RECOVERY B**, subject to new explicit retirement authorization.
Actual retirement: **NOT RUN**. PostgreSQL bootstrap and Gate 4 remain **BLOCKED / NOT RUN**.
Date: 2026-10-28 UTC. Branch Fase_3, HEAD/origin/Fase_3
92d29cd16727a151336f293b0cea9cdf711d74a6. Pending mount-remediation changes were preserved.
No original HOLD, expired permit, container, volume, network, image or database was changed.

## Scope and observed state

The [mount correction](phase3b-mount-remediation.md) remains present and passes native
configuration validation. The affected ID remains exactly
dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8,
name dbresilience_phase3_pitr-primary-1. Docker was already active, context default; no daemon
start/restart/configuration change occurred. Native discovery confirms created, Running=false,
PID=0, RestartCount=0 and zero StartedAt/FinishedAt. No PostgreSQL process or financial query ran.

Pinned historical manifests authenticate the original creation/authorization/HOLD records and
the last permit fingerprint. Fresh root-peer Docker inspection checks the full approved image,
environment, labels, security settings, sources/destinations, NoCopy and strict ReadOnly/RW
semantics. It matches the historical held inventory, not an operator-supplied replacement JSON.
The Gate 2 receipt HMAC, private credentials and original repository/volume/network enrollment
are revalidated. The complete ID is fixed in code; the CLI offers no alternative target.

All four enrolled Phase 3 volumes still report 0 bytes. Three are referenced by the retained
container; recovery data is not mounted. The Phase 3 bridge has no active endpoint. Three
historical laboratories remain exited/restart count zero with identical inspected metadata.
Original PostgreSQL/Oracle volumes, eight networks and five images match the baseline.
Final inventory: four containers, eight volumes, eight networks, five images. These are metadata
and zero-size checks, not a byte-for-byte filesystem audit or live mount-permission proof.

The dry-run source/plan was refreshed after qualification. Final recorded plan SHA-256:
a656bd73db8658d9462f9230c50d0b31ac7a37efe264334a126546091f1888f6.
The plan is immutable and binds the exact resource state, source/Git hashes, daemon, historical
control fingerprints and filesystem device. Available bytes are checked fresh rather than
equality-bound because host capacity changes continuously. The final dry-run observed
**18389430272 available bytes**, about 17.13 GiB, above conservative 15 GiB admission. No reduced
profile, capacity reservation, cleanup or threshold change was selected.

## Controller and native request boundary

New modules: src/dbresilience/phase3_retirement.py and scripts/phase3_recovery_b.py.
They reuse root-peer bounded Docker transport, canonical GatePlan, interactive GateApproval,
descriptor-based private storage, existing mount/credential guards and native inventory.
The shared gate registry adds recovery-b; transport uncertainty now treats DELETE as mutation.
The existing provisioner still cannot delete, and the bootstrap/planner guards are unchanged.

Default invocation is read-only, without --execute:

```bash
.venv/bin/python -B scripts/phase3_recovery_b.py
```

It checks original evidence, no prior B attempt, fresh authenticated native state, exact
never-started properties, mounted-resource descriptors, empty volume usage, ports and capacity.
It records private observations/source/plan evidence and prints a sanitized plan/hash. No
retirement intent, resolution receipt or execution grant is created in this mode.

Future --execute requires prior explicit human permission plus a new interactive, single-use
challenge tied to the exact reviewed plan. A flag, historical receipt, JSON, label, environment
variable or consumed bootstrap approval is insufficient. Current approval expires after
60 seconds; ordered execution actions expire after 180 seconds. The old bootstrap permit must
remain expired and hash-identical as historical evidence; it is not the retirement grant.

The sole permitted destructive route is:

```text
DELETE /containers/dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8?v=false&force=false&link=false
```

The whitelist requires that exact path, flags and order, with no request body. Other IDs,
extra/missing parameters, true flags and container/volume/network/image operations are refused
before connection. There is no start, stop, exec, kill, image build/pull or arbitrary deletion
capability. Docker's [official removal client](https://github.com/moby/moby/blob/master/client/container_remove.go)
corroborates the v/force/link options; no real DELETE was used to test their effects here.

## One-use execution and uncertainty

The future batch reserves an exclusive 0600 .local/phase3/recovery-b.intent.json and fsyncs
file/directory before any destructive I/O. Its existence permanently blocks another attempt,
including a fresh process/approval. Partial intent creation also blocks; no automatic cleanup
or retry exists. Two local contenders cannot both acquire that exclusive intent.

After reservation, the controller reobserves identities/control files/capacity and recomputes
the plan/source hash before the single DELETE. Any concurrent change holds without deletion.
The native request has a 30-second client deadline. Closing that client does not prove daemon
cancellation. Timeout, malformed response, transport cleanup failure, non-204 result or missing
confirmation produces HOLD/UNKNOWN or incomplete state, preserves the intent and forbids retry.

HTTP 204 alone is insufficient. Post-inspection must confirm exactly the target's absence,
all other containers unchanged, every volume/network/image identity preserved and four zero-byte
Phase 3 volumes. Only the expected image reference-count decrease may differ. Original private
controls/enrollment are authenticated again before writing the separate signed resolution.

These requests do not atomically compare state and delete. Exclusive local intent and final
reinspection prevent controller races; they cannot exclude another trusted Docker administrator
starting/stopping the target between requests. force=false protects against removal of a running
container, not every possible start/stop race. v=false preserves persistent volumes. A controlled
window without outside Docker mutations is required; host/Docker administrator trust and TOCTOU
limits remain explicit. No guarantee against a malicious administrator is claimed.

## Historical HOLD versus resolution receipt

The original abort-hold.json and expired bootstrap.permit remain untouched, private and
single-link/regular. Their authenticated fingerprints are part of the plan. No original grant
is reactivated, no permit is renewed and no global ignore/clear-hold option exists. Any additional
failed batch's HOLD blocks B; only this exact historical failure is acknowledged for retirement.

Successful future retirement writes a new exclusive 0600 recovery-b.resolution.json containing
target ID, plan/source/native hashes, original HOLD/permit fingerprints, HTTP outcome, UTC time,
and HMAC using the enrolled private signing key. It states bootstrap_authorized=false. The
original HOLD remains historical evidence. New intent/resolution files are absent in the actual
lab after this preparation; positive receipt creation was tested only in temporary fixtures.

The resolution documents only retirement. The existing bootstrap CLI still rejects the
original HOLD and occupied expired-permit pathname even after a successful B receipt. A later,
separately authorized Gate 3 preparation must review that receipt, preserve original controls,
prepare a fresh permit/plan and obtain a distinct bootstrap grant. No such transition is
silently implemented by B; there is no automatic create/start chain.

## Verification and evidence

The complete safe suite passed **1232 tests in 5.19s**, zero failed/skipped, adding 58 cases
to the previous 1174 baseline. Focused B tests passed **58 in 0.38s**. Coverage includes every
requested negative identity/state/mount/HMAC/HOLD/grant/deletion/concurrency case, source drift,
persistent replay blocking, signed receipt semantics and raw transport timeout/decode/cleanup
uncertainty. All DELETE calls are fake, under the unit fixture that denies live Docker sockets.
Dry-run CLI tests prove no grant request or execution call occurs.

Ruff lint and format passed (74 files). Syntax, JSON/JSONL, references, dependencies, privacy,
historical hashes and git diff --check are indexed in the
[sanitized evidence](../../evidence/phase3b-recovery-b/README.md). Full native observations and historical
control references remain private. Initial import-order/unused-import lint findings were fixed;
the first and final focused runs and separate dry-run plans remain retained. Mocks are not
evidence of actual Docker retirement, PostgreSQL bootstrap or recovery.
The recorded static check validates 74 Python files, 8 Bash scripts, 219 public JSON/JSONL
files and 110 local references across 9 relevant Markdown documents. Dependencies match the
existing validated environment. Exact secret/prefix and legacy raw-secret hash scans pass;
encoded forms and Git object history are outside that scan. The Git index remains empty.

## Exact future authorization boundaries

1. Independently review the implementation, evidence and final dry-run. Refresh all observations
   and source hashes immediately before any action; the recorded hash is evidence, not a token.
2. Authorize **only** retirement of the fixed never-started ID through the exact false-flag DELETE.
   Then invoke the controller with --execute in an attended session and consume a fresh challenge.
3. Preserve original controls, all volumes/network/image and every attempt. On uncertainty, stop,
   inspect and request review; do not automatically retry. Confirm deletion and signed resolution.
4. Stop after B. A second independent authorization is needed for fresh creation, PGDATA
   initialization, SQL verification, monitored bootstrap and clean shutdown. New approval/permit
   lifecycle and the original HOLD's acknowledgment must be separately reviewed at that gate.

No deletion, container creation/start, SQL, real WAL, pgBackRest, backup/restore/PITR, Docker
restart, SIGKILL, Git publication or Phase 4/5 operation occurred. Gate 3 and Phase 3B are not
complete; RPO/RTO remain NOT VERIFIED. Stop for review and request retirement-only permission.
