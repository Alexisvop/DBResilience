# Gate 3 Recovery B controlled retirement

Date: 2026-10-29 UTC. Result: **REMOVED_CONFIRMED**, retirement scope only.
Gate 3 bootstrap, PostgreSQL initialization and Phase 3B acceptance remain **NOT VERIFIED / NOT RUN**.
The [controller preparation](phase3b-recovery-b.md), [reboot correction](phase3b-recovery-b-reboot.md)
and all previous evidence are preserved.

## Authorization and preflight

The operator explicitly authorized only retirement of the exact never-started primary:
dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8,
name dbresilience_phase3_pitr-primary-1. Branch Fase_3; HEAD/origin/Fase_3
d8bbcdc595f66dee9abb7ca2c38e13a654df8444. Pending changes matched the reviewed correction;
source/public manifests, source fingerprint, Git identity and pending diff remained unchanged
through execution. No staging, commit, push, merge or source-code edit was performed.

Docker was already active, enrolled daemon/default context unchanged. Fresh native preflight
authenticated the built-in bridge recreation through the existing journal/boot/invocation and
docker0 policy. Only its historical Id/Created differences were accepted. The four Gate 2
volumes, dedicated network, repository identity, HMAC, distinct private credentials, image,
protected laboratories and Oracle metadata matched. The exact target was created, Running=false,
PID=0, RestartCount=0, with no recorded start/finish. Both reserved ports were free.
Four volume sizes remained zero; no prior B intent/resolution existed. Original HOLD and
expired bootstrap permit were authentic and unchanged. Mounted live filesystem permissions
were not inferred from a container that never started.

Available bytes at fresh preflight: **16521637888**, above conservative **16106127360**
(15 GiB). No cleanup, smaller profile, threshold modification or storage reservation occurred.

A new dry-run returned READY FOR CONTROLLED RECOVERY B, exit 0, dry_run=true and
bootstrap_authorized=false. Its newly recomputed plan hash was
**6a3cb71ae6e86983949674f762cf1d76c51090980badc9456dd35169e4533e87**.
It matches the earlier hash because the bound resources/source were unchanged; it was not
reused as authorization. The execute invocation independently reobserved and rebuilt its plan.

## Observed execution

The official controller ran once:

```bash
.venv/bin/python scripts/phase3_recovery_b.py --execute
```

It issued a fresh interactive challenge on a TTY. The operator personally supplied the exact
response; that response was relayed verbatim. The controller validated and consumed the new
one-use grant. No fabricated response, expired approval or environment override was used.
Private console output and controller records retain the complete evidence; the challenge
and response are excluded from public artifacts.

The controller durably reserved its exclusive intent, revalidated current source/native
state and sent exactly:

```text
DELETE /containers/dc023e3823d3b21052fc6c75c7a5b56894943a1436200220ae6b812d689341f8?v=false&force=false&link=false
```

Observed native HTTP status: **204**. Official controller result: **REMOVED_CONFIRMED**,
process exit **0**, bootstrap_authorized=false. No retry, forced deletion, volume removal,
container creation/start/stop, signal, daemon change, SQL or pgBackRest command was issued.

## Independent post-verification

A separate read-only reader authenticated the new HMAC-signed resolution and its exact target,
plan, HTTP status, original-control fingerprints and bootstrap_authorized=false. Native
inventory hash matched the resolution; the target was absent. The existing verify_removed
guard confirmed that exactly this container disappeared, every other container/volume/network/
image remained unchanged, and only the allowed image reference-count difference occurred.

| Inventory | Before | After |
| --- | ---: | ---: |
| Containers | 4 | 3 |
| Volumes | 8 | 8 |
| Networks | 8 | 8 |
| Images | 5 | 5 |

All three historical PostgreSQL laboratories remain exited with zero restart count and
unchanged inspected metadata. Oracle resources and original PostgreSQL volumes are preserved.
All four enrolled Phase 3 volumes remain 0 bytes. The approved image remains
sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a.
The dedicated Phase 3 network, credentials, repository enrollment, original HOLD and expired
permit are unchanged. New intent and resolution files are private regular 0600 files; their
presence blocks replay. The original HOLD was neither removed nor silently superseded.

Available bytes after independent post-verification: **16521093120**, about **15.39 GiB**.
The interval decrease of 544768 bytes includes host activity/evidence and is not isolated
container-retirement storage accounting. Shared-host storage and limited unreserved headroom
remain; no claim of meaningful reclaimed image/volume capacity is made.

## Validation, evidence and limits

No runtime source changed. The previous 1268-pass safe unit qualification was authenticated
as historical evidence, not rerun or counted as a new test result. Current static/privacy,
JSON, reference, dependency, preservation and Git checks are linked in the
[sanitized evidence index](../../evidence/phase3b-recovery-b-execution/README.md). Full native
inventories, HTTP records, operator grant, intent/resolution, console and hashes remain private.

Native metadata and zero-byte size checks do not prove byte-for-byte database preservation
or future bootstrap/mount permissions. GET/DELETE remains subject to trusted Docker administrator
TOCTOU limits. No timeout/unknown completion occurred in this execution. No PostgreSQL recovery,
WAL/archive durability, BK-01, PITR, RPO or RTO was verified.

## Next independent authorization boundary

Stop after retirement. Existing bootstrap guards still reject the original HOLD and occupied
expired-permit pathname. The signed B resolution is retirement evidence, not bootstrap authority.
Before a separately authorized fresh creation, review a narrow acknowledgment of this exact
resolution, preserve/archive the old permit without reuse, and prepare a new exclusive
time-bound permit/plan. Do not clear the original HOLD or add a generic bypass.

Future authorization must name only the new Phase 3 primary, the four enrolled Gate 2 volumes,
approved image/network, official PostgreSQL 18.6 initialization, roles/marker/authentication,
bounded monitoring and owned orderly shutdown. Recovery startup, Gate 4, WAL/pgBackRest operations,
backup/restore/PITR and later phases remain outside that permission. Resource absence, empty
PGDATA, fresh capacity, receipts, source hashes and all guards must pass again before creation.
