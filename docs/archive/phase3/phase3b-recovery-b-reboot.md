# Recovery B reboot reconciliation

Scope: read-only discovery correction, synthetic tests and one fresh dry-run. No retirement,
container start, PostgreSQL initialization or credential change is authorized by this report.
The [original controller report](phase3b-recovery-b.md), [mount correction](phase3b-mount-remediation.md)
and historical evidence remain available. Branch Fase_3; initial HEAD/origin/Fase_3
d8bbcdc595f66dee9abb7ca2c38e13a654df8444; initial working tree and index were clean.

## Root cause and correction

After reboot, native Docker observations differed from the authenticated held inventory only
in the built-in bridge Id and Created fields. The previous read-only preflight independently
proved legitimate daemon initialization, but collect -> plan_retirement -> validate still
required exact inventory equality and returned retirement_native_state_changed. No current
execution plan was produced by that blocked attempt; its evidence remains private and unchanged.

Recovery B now accepts exact equality directly, or calls the existing reconcile_default_bridge
validator with fresh locally collected provenance. It never replaces the historical inventory,
changes its pinned hashes or accepts an operator JSON as authorization. Only bridge Id and
Created may differ. All custom networks, network membership, IPAM/gateway, driver/scope,
options/labels, attached containers, daemon, images, volumes and protected container metadata
must match. The default_bridge flag and docker0 association must remain explicit.

The trusted reader obtains the current boot ID, Docker systemd invocation, bounded current-boot
journal, IPv4 interfaces and routes. The journal must contain exactly one matching Starting up
and completed initialization pair for that boot/invocation. The historical bridge must predate
initialization; the new creation must fall within that initialization interval. docker0 must
retain 172.17.0.1/16 and the corresponding route. Missing, failed, truncated or inconsistent
observations fail closed. The existing reader imposes 5-second deadlines, a bounded output size,
fixed command allowlists and confirmed child cleanup. No shell, firewall mutation or daemon
restart is used. Reconciliation explicitly states authorized_for_execution=false.

The fresh plan binds both full inventories, native target configuration, historical controls,
source/Git hashes and the validated reconciliation summary including boot/invocation identity.
Raw journal/interface records remain private observation evidence; they are revalidated rather
than hashing volatile journal counters or unrelated host routes into the plan. Any changed
approved inventory or provenance identity changes the plan or blocks validation. The inherited
source fingerprint already covers phase3_reconciliation, backup_process, phase3_control,
phase3_provision, credentials/private-path helpers and this controller. Tests verify that
editing the reconciliation dependency changes the source fingerprint.

All previous ID/mount/ReadOnly/RW/NoCopy, HMAC, original HOLD, expired bootstrap-permit,
never-started/PID/restart, empty-volume, 15 GiB admission and one-use grant checks remain.
The expired bootstrap permit is authenticated historical evidence, never a valid retirement
grant. Reservation/unknown-outcome holds, no automatic retry and exact false-flag DELETE
allowlists remain unchanged. Future execution reobserves and recomputes the plan before and
after exclusive intent reservation; reconciliation cannot renew an expired or reused grant.

## Safe qualification

Focused recovery/reconciliation tests passed **110 in 0.65s**, including 94 Recovery B cases.
The complete safe unit suite passed **1268 in 5.85s**, zero failed/skipped, exit 0, adding
36 cases to the 1232 baseline. These are synthetic observations and fake execution only.
Cases cover unchanged/proven recreation, foreign identities/resources, network configuration,
missing/inconsistent provenance, timestamps, docker0 routes, concurrent inventory/invocation
changes, stale grants, source fingerprints, dry-run refusal to execute and existing replay guards.
The unit fixture prohibits live infrastructure processes, native Docker sockets and PostgreSQL.
Pytest bytecode/cache writing was disabled and unique private temporary directories were used.

Ruff lint passes. Ruff format --check src scripts tests passes for 74 files. A broader format
check over the repository returned 1 because three existing historical Markdown documents
would be reformatted; they were preserved, and that diagnostic remains separate from the
passing code-format check. No historical documentation was reformatted to hide that result.
Syntax, JSON/JSONL, dependencies, Markdown references, preservation, scoped secrets/paths and
diff checks are indexed in the [new evidence](../../evidence/phase3b-recovery-b-reboot/README.md).

## Verified dry-run and preservation

The single real invocation of .venv/bin/python scripts/phase3_recovery_b.py returned
**READY FOR CONTROLLED RECOVERY B**, exit 0, dry_run=true, bootstrap_authorized=false.
Plan SHA-256: **6a3cb71ae6e86983949674f762cf1d76c51090980badc9456dd35169e4533e87**.
The new plan is evidence of current validation, not permission to retire or initialize.

Trusted current observations verified daemon 29.9.2/default context and the immutable approved
image sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a.
The built-in bridge changed from
88fabe0fe096c86a0fe7c5893525c04d753f10a9034e3b076cbf380c34a2dba1 to
319c0ae7d25b62ae4c202a4f6e7ac03cc0b5ed5aa2125d04ff7bc2f893cdb4c8; only Id/Created
differed, with current-boot/invocation initialization evidence and docker0 checks passing.
Historical snapshot and manifest hashes were retained unchanged.

Fresh admission observed **16526503936 available bytes**; the CLI observed **16526340096**.
A final statvfs sample recorded **16526155776 bytes**, about 15.39 GiB, above conservative
15 GiB admission, with limited unreserved headroom. No threshold, budget or storage was changed.
These are host filesystem readings; interval differences include unrelated host activity and
evidence, not isolated Docker consumption. No space is reserved by passing admission.

The exact dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8 remains created,
Running=false, PID=0, RestartCount=0, zero start/finish timestamps. All four enrolled volumes
remain 0 bytes; image, dedicated network and all protected/Oracle metadata match the accepted
post-reboot checkpoint. Inventory remains four containers, eight volumes, eight networks and
five images. Historical laboratories remain exited. HMAC/credentials and the original HOLD
and expired permit were authenticated without changing them. Retirement intent and resolution
remain absent. No DELETE, grant request, signal, PostgreSQL or other Docker mutation occurred.

One private evidence recorder collided with the raw preflight snapshot filename after the
collector printed PASS. Both original snapshot and output were preserved; the recorder's
FileExistsError/exit 1 was documented separately without repeating discovery or altering the
guard. The subsequent dry-run completed and independently revalidated the observations.

## Limits and authorization

Native metadata and zero volume sizes do not establish live filesystem mount permissions or
byte-for-byte preservation. No PostgreSQL process, initdb, SQL, WAL, backup or restore was run.
Host/Docker administrator trust, GET/DELETE TOCTOU limits, shared-filesystem failure domain,
unreserved free space and possible future journal truncation remain limitations. Missing boot
provenance blocks rather than falling back. No off-host durability or RPO/RTO is established.

Only a fresh successful dry-run may be reviewed for separate explicit retirement authorization:
the fixed never-started container, force=false, v=false, link=false, preserving every volume,
network, image, credential and original control artifact. Creation/PGDATA/bootstrap require a
second independent authorization. Gate 3 and Phase 3B are not complete; Gate 4 remains NOT RUN.
