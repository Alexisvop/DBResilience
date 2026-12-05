# Gate 3 Stage C operational attempt

> **Update 2026-12-05:** superseded by the [Recovery C closure](phase3b-recovery-c-closure.md).
> The primary shut down cleanly (exit 0) on 2026-10-29 05:58 UTC during a host poweroff,
> when the Docker daemon sent SIGINT. The "still running" observations below are historical.

Date: 2026-10-29 UTC. Verdict: **BLOCKED**. The new primary remains **RUNNING** at the
read-only reconciliation sample. Do not retry bootstrap, initialization or shutdown automatically.
Gate 3 and Phase 3B are not complete. Gate 4, backups, restore and PITR remain **NOT RUN**.

## Preflight and authorization

Fase_3, HEAD/origin/Fase_3 ead09aeda49f031dd3aa6e58ff2a3fc91f68425b; initial Git tree/index clean.
Reviewed production source hashes matched the previous 1319-pass safe qualification. No source
change, commit or push occurred. Docker 29.9.2 was active in default context; no restart or
configuration change was performed. CPython 3.14.8, 12 available CPUs and 3238658048 bytes
available RAM were observed. Fresh filesystem admission measured **23206592512 available bytes**,
above the additional 18 GiB operational gate. Original 15 GiB admission and 3 GiB hard stop remained.

Recovery B HMAC, retired-target absence, original HOLD/expired permit, four empty/unused Gate 2
volumes, dedicated network, approved image, credentials and three stopped historical labs
passed read-only verification. Ports 55435/55436 were free. A fresh supported dry-run passed,
exit 0, with no grant issued. Its newly recomputed plan hash was
041fca286c8ef88145198dec770fcfed372426b6c923b642cef62ce6100ac510.
Source/Git fingerprint: 5df50479bd754d9190967ee60785f73cfe1dae5e085e35fd19a09ed39c416bd4.

The operator separately authorized Stage C and personally supplied the official new TTY
challenge response. That exact response was relayed without fabrication. The controller
validated/consumed it once. Another 18 GiB check immediately before forwarding the response
measured 23205060608 available bytes. Challenge/response and signing material remain private.

Executed once:

```bash
.venv/bin/python scripts/phase3_bootstrap.py --post-recovery-b --execute
```

The controller created the versioned reservation/permit and preserved all historical controls.
No existing permit was moved, overwritten or reused. Failed artifacts remain for audit.

## Observed sequence

| UTC event | Observation |
| --- | --- |
| 02:38:40.583723 | New bootstrap authorization recorded |
| 02:38:41.226318 | Signed post-recovery reservation recorded |
| 02:38:41.880022 | One primary creation, HTTP 201 |
| 02:38:43.062276 | Start returned HTTP 204 |
| 02:38:43.140538 | Readiness refused with bootstrap_authentication_or_transport_failed |
| 02:38:43.187495 | One owned SIGINT shutdown request submitted, Docker timeout -1 |
| 02:38:44.195 | initdb completed according to PostgreSQL logs |
| 02:38:44.523 | Temporary initialization server received fast shutdown |
| 02:38:47.659 | Temporary initialization server shut down |
| 02:38:47.735 | Official entrypoint reported initialization complete |
| 02:38:47.780 | Final PostgreSQL server reported ready to accept connections |
| 02:39:13.192662 | Shutdown client deadline produced NativeUnknown; no retry |

Container: dbresilience_phase3_pitr-primary-1.
Full ID: e2b6f82f39e85025fafcbf9aac0e84d5543eb4632113d978b610a1fabe3fae50.
Approved image: sha256:4719a8c7563c0d9b949809589710046cec0da3bfce7a29ba665c57c848f4701a.

The controller exited **2 / BLOCKED**, with bootstrap_unknown_or_incomplete_requires_review.
This is an actual readiness/shutdown failure before monitoring, not the expected HOLD at the
end of a successful 300-second monitoring window. No retry or manual stop was issued.

## Initialization evidence versus missing SQL proof

Logs show initdb initializing only /var/lib/postgresql/18/docker, checksums enabled, the official
entrypoint creating a database and sourcing the approved initialization script. PostgreSQL
18.6 (Debian 18.6-1.pgdg12+2) subsequently started as the final server. No Phase 1/2 SQL was run.
These logs prove real initialization/start, not authenticated acceptance of the complete catalog.

No successful authenticated SQL readiness receipt was produced. System identifier, actual roles/
privileges, positive/negative authentication, marker, effective settings and initial catalog
remain **NOT VERIFIED**. The original driver exception/SQLSTATE was not retained: the controller
classified it as authentication_or_transport_failed. The timeline places that refusal before
initialization completion; a startup-transient classification issue is a hypothesis requiring
independent review, not a proven credential failure. No new SQL connection was attempted to
bypass or retry the failed normal flow.

The existing monitor was **NOT RUN**. No 300-second metric series or SQL-derived WAL inventory
exists. A port and the server's ready log are not authenticated readiness evidence.

## Shutdown and current state

The sole shutdown request was:

```text
POST /containers/e2b6f82f39e85025fafcbf9aac0e84d5543eb4632113d978b610a1fabe3fae50/stop?signal=SIGINT&t=-1
```

The client deadline was 30 seconds, with no Docker SIGKILL escalation. Timeout is **UNKNOWN**;
closing the client did not stop the remote server. Independent read-only inspection confirmed
Running=true, RestartCount=0, OOMKilled=false and live postgres processes under the owned main
process. ExitCode=0 while running is not a successful-exit result. No final stopped state,
final-server clean shutdown or absence of orphan processes is established.

The shutdown lines in initialization logs belong to the temporary server; the final server
started afterward and remains running. They must not be counted as successful final cleanup.
A new signal requires independent authorization and a reviewed fresh cleanup mechanism bound
to this exact current ID/state; the consumed in-memory grant cannot be rearmed or replayed.

## WAL, resources and preservation

The final server logs repeatedly show archive command exit **78** from the held Gate 4 worker.
No archive permission was installed and no real pgBackRest archive-push/stanza/check/backup/
restore operation ran. This is visible expected archive refusal, not successful WAL durability.
SQL archive counters and exact local/generated WAL sizes remain unavailable. Do not delete WAL.

At the first reconciliation sample the primary volume reported **65455240 bytes**, growing to
**82393400 bytes** at the final sample; recovery_data,
repository and wal_archive reported **0 bytes**. Three primary-related mounts have one reference;
the recovery volume remains unused. Metadata/labels/identities of all eight volumes are unchanged.
The first reconciliation observed **23138791424** filesystem available bytes; the final sample
observed **23121551360**, about 21.53 GiB, with the primary still running. Differences include host activity,
Docker metadata and evidence; they are not isolated PGDATA/WAL allocation measurements.

All three historical container projections are identical and remain exited. Oracle and unrelated
images/networks/volume metadata are preserved. This is not byte-for-byte database verification.
The own primary's mounts/security/image configuration passed read-only native validation.

Global bootstrap preservation validation additionally returned **bootstrap_lab_network_changed**.
On the dedicated lab network, changed fields are Containers and Status. Containers contains the
owned endpoint; Status.IPAM counters changed from IPsInUse=3/DynamicIPsAvailable=253 to 4/252.
The guard currently accounts for Containers but not that native Status change. It was not relaxed;
complete global preservation acceptance remains failed pending review. This is separate from the
earlier SQL-readiness failure. Built-in bridge and custom network identity/configuration did not
otherwise change in the captured comparison.

## Acceptance and evidence

| Criterion | Result |
| --- | --- |
| Fresh preflight, >18 GiB and personally supplied one-use approval | PASS |
| One scoped creation/start, approved image and real initdb | PASS |
| PostgreSQL 18.6 process/log evidence | PASS |
| Authenticated SQL identity/catalog/settings/authentication | NOT VERIFIED |
| Native mount configuration | PASS |
| Worker-reported filesystem ownership via authenticated SQL | NOT VERIFIED |
| Existing bounded 300-second monitor | NOT RUN |
| No Gate 4 or real backup/archive-push/restore/PITR | PASS |
| Graceful final shutdown | FAIL / UNKNOWN; primary still running |
| Original controls and historical/Oracle projections | PASS at read-only sample |
| Whole-lab preservation guard | FAIL: own network Status field |
| Gate 3 operational acceptance | BLOCKED |

Private operational logs, original grant, new reservation/permit, HTTP events, native snapshots,
processes and hashes remain under .local/. Public sanitized evidence is indexed
[here](../../evidence/phase3b-gate3-stage-c/README.md). Prior 1319 unit passes are historical source
qualification, not a new successful operational run. Final static checks are recorded separately.
Production source is unchanged; no corrective implementation or additional live attempt was made.

Next: independent review and separately authorized reconciliation of the still-running owned
primary's shutdown, preserving PGDATA/container/volumes and both HOLDs. Then review readiness
startup error classification, initialization-phase signal handling and network Status modeling
with safe tests before any later runtime grant. Never reset/reinitialize this nonempty volume,
reuse a consumed permit, delete artifacts or automatically proceed to Gate 4.
