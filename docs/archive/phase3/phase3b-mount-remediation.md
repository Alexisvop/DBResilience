# Gate 3 mount serialization remediation

Status: **remediation verified; Gate 3 execution remains BLOCKED**.
Date: 2026-10-28 UTC. Branch Fase_3, HEAD/origin/Fase_3
92d29cd16727a151336f293b0cea9cdf711d74a6. The initial worktree/index were clean. No Git
mutation, Docker mutation, database connection or filesystem change inside a volume occurred.
The [failed attempt](phase3b-gate3-report.md) and its original evidence remain unchanged.

## Root cause and scoped correction

Moby's official Mount type declares ReadOnly as bool with json omitempty. The standard
encoding/json v1 semantics omit a false Boolean. This explains the captured native
HostConfig.Mounts representation; a missing key is distinct from explicit JSON null.
Sources: [Moby Mount](https://github.com/moby/moby/blob/master/api/types/mount/mount.go),
[Go JSON Marshal](https://pkg.go.dev/encoding/json#Marshal).
These sources corroborate the observed representation; the master reference is not a claim
of a byte-identical installed release source tree. No downloaded code was executed.

The old equality check used get(ReadOnly), yielding None for omitted false values. Actual
private snapshots confirm this for all three approved writable volumes, with inspection
Mounts.RW=true. Before the correction, fresh read-only validation reproduced
bootstrap_mount_configuration_changed. Afterward, the same complete native configuration
passes validate_created_container() without modifying the observation or authorizing start.

| Representation | Approved plan | Result |
| --- | --- | --- |
| ReadOnly absent, Type=volume | ReadOnly exactly False | Accept only with all other guards and RW exactly True |
| ReadOnly explicitly False | ReadOnly exactly False | Accept only with all other guards and RW exactly True |
| ReadOnly explicitly True | Writable volume | Reject |
| ReadOnly null, integer, float, string, array or object | Any mount | Reject |
| ReadOnly absent or False | Private read-only bind | Reject |
| ReadOnly exactly True | Private read-only bind | Accept only with RW exactly False and all other guards |
| ReadOnly absent | Approved read-only volume | Reject |

There is no generic Boolean conversion or global default. Type/Source/Target equality,
volume Name, bind Source, Destination, exact RW, NoCopy and BindOptions checks remain.
Approved, configured and inspection mount sets must have unique destinations and exact
membership/counts. A configured duplicate could previously hide an omitted configured entry
when the independent inspection list was complete; explicit uniqueness now closes that case.
The plan itself rejects duplicate targets and non-Boolean ReadOnly values.

Container/image/project labels, environment, port/security configuration, enrolled resource
checks and credential/directory/symlink guards are unchanged. The controller still holds
before start on genuinely unsafe mounts. No resume/delete API, lifecycle exception, grant
reuse, environment override or HOLD bypass was introduced.

## Actual retained state and private evidence

Container dbresilience_phase3_pitr-primary-1:
dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8.
Both inspections confirm created, Running=false, PID=0, RestartCount=0 and zero StartedAt/
FinishedAt timestamps. No PostgreSQL server has run. All four Gate 2 volumes report 0 bytes;
the three writable mounts remain referenced by the retained container, not unused volumes.
Native metadata exactly matches the previous held final snapshot, including daemon, image,
Phase 3 network and the three historical stopped laboratories. Oracle and historical volume
metadata are preserved. Both reserved host ports remain free. No financial contents were read.

The original HOLD's SHA-256 matches its original private manifest. The expired permit remains
present, regular/single-link/0600, with correct project/stanza/repository identity, bounded
format and original issuance-time relationship. Current before/after hashes of both files
match; neither was deleted, replaced, renewed or reused. The original creation did not record
a permit-file hash, so historical byte identity of that permit is not independently proven.
Credential ownership/modes, four distinct hashes and receipt HMAC were revalidated privately.
No secret, nonce, credential fingerprint or private host path is published.

Zero volume sizes plus no start establish no initialized PGDATA in the observed lab; they
are not a byte-for-byte filesystem audit or a live mount-permission verification. The latter
still requires the authorized guarded worker before its first write.

Available bytes before: **18427215872**; after safe tests/read-only observation:
**18416730112** (about 17.15 GiB). The conservative 15 GiB admission and 3 GiB hard stop,
all WAL thresholds and growth/freshness rules are unchanged. Shared-host changes and test
evidence affect free space; these readings neither reserve capacity nor measure PGDATA growth.

## Tests and limitations

The complete new safe run passed **1174 tests in 5.05s**, zero failed/skipped, exit 0.
The focused bootstrap module passed **132 in 1.66s**. Forty-six cases were added to the
1128 baseline, and the old serialization reproducer now asserts the corrected acceptance.
Existing explicit-false, Docker identity, label, HMAC, credential/symlink and authorization
tests remain in the passing suite. New cases cover strict Boolean types, missing read-only
bind fields, source/destination/substitution, duplicate/missing/extra mounts, NoCopy, unsafe
bind options and RW inconsistencies. Three fake-controller cases prove no start request is
submitted after an unsafe mount inspection. Mocks create no real container.

Ruff lint and format passed for 71 files. Python/Bash syntax, JSON/JSONL, Markdown references,
dependency consistency, secret/path scan and git diff --check are recorded in the
[evidence index](../../evidence/phase3b-mount-remediation/README.md). Historical reports/manifests
remain unchanged. No real startup, initdb, SQL, archive, backup, restore, PITR or signal ran.
Actual bootstrap and clean shutdown are still NOT VERIFIED; no RPO/RTO measurement exists.
The recorded static check parsed 71 Python files, checked 8 Bash scripts and 216 public
JSON/JSONL files, and verified 95 local links across 7 relevant Markdown documents. Exact
local-secret/prefix and legacy raw-secret hash scans passed; encoded forms and Git object
history are outside that scan. The index is empty; all changes remain unpublished.

## Resolution alternatives — proposals only

Both options require a new explicit approval, fresh native observations, current source/Git
hashes and a one-use grant. The consumed grant and expired permit cannot be reused. Preserve
the original HOLD and private permit as immutable evidence; do not simply clear the hold.
Any future controller must acknowledge this one exact held attempt through an append-only
reviewed resolution record, bound to the original HOLD hash and resource ID. Other holds
must continue to block. Such a resolution mechanism is **not implemented by this correction**.

| Alternative | Benefits | Required future controls | Cost/risk |
| --- | --- | --- | --- |
| A: revalidate and resume this ID | Retains the container; fewer Docker mutations | Dedicated exact-ID resume enrollment, new grant, safe permit lifecycle at the existing bind source, owned shutdown capability for a previously created target | Adds a new execution path; existing create-only ownership assumptions cannot be reused silently |
| B: retire only the never-started container, then fresh controlled creation | Keeps the existing fresh-create and ownership model | Explicit exact-ID retirement authorization, verified created/PID=0/never-started/zero-byte state, preserved diagnostics, no force or volume removal, new bootstrap grant | Deletes that container object; requires one extra audited lifecycle action |

**Recommendation: B**, because it introduces less change to the existing start/ownership
model and is simpler to audit. It is not automatically safer to delete resources: retirement
is separately authorized and must preserve all four volumes, network, image, secrets and
original HOLD. A remains viable if retaining the exact container object is preferred, but
requires a larger narrowly reviewed resume implementation. Neither option was implemented
or executed during this remediation.

## Exact proposed B recovery sequence

1. Independently review this correction and the retained failure evidence. Verify fresh
   branch/source, daemon/context, exact ID/name/image/labels/mounts/network, zero start/PID,
   unchanged enrollment, volume bytes and conservative capacity. Any mismatch blocks.
2. Prepare and test a narrow one-use resolution mechanism. Preserve the original HOLD and
   expired permit; append an authenticated record naming only this failed attempt. A new
   active permit must be a new nonce/time-bound authority, created exclusively after approval;
   archiving/retiring the old active permit pathname also needs explicit authorization.
3. With separate authorization, remove **only** the exact never-started container using a
   non-forced, no-volume-removal operation. API template: DELETE /containers/EXACT_ID with
   force=false and v=false. This route is currently absent from the controller; there is no
   generic deletion flag or command to run now. Never remove an unexpected/running target.
4. Reconcile the observed retirement and preserved volumes/network/image before any new
   work. On timeout/unknown outcome, hold and inspect; do not retry deletion or creation.
5. Obtain a fresh reviewed bootstrap plan and one-use grant for the newly created primary.
   Reuse only the enrolled Gate 2 volumes, never old execution authorization. Preserve all
   mount/empty-destination checks, official entrypoint, restricted roles and held archiving.
6. If separately authorized, initialize/start only that primary, verify SQL identity/settings/
   roles/marker and approved initial data, monitor at most 300 seconds, then perform owned
   SIGINT clean shutdown without SIGKILL escalation. Preserve every artifact on failure.

Gate 4, pgBackRest/WAL operations, backup/restore/PITR, image changes and Git publication stay
outside this recovery proposal. Neither option is executable with the current HOLD in place;
no claim of completed Gate 3 or Phase 3B is made. Stop for external review and new specific
authorization before resolving the retained container or attempting bootstrap again.
