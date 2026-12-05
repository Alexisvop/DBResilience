# Recovery C: unknown shutdown reconciliation

> **Update 2026-12-05:** superseded by the [Recovery C closure](phase3b-recovery-c-closure.md).
> The primary shut down cleanly (exit 0) on 2026-10-29 05:58 UTC during a host poweroff,
> when the Docker daemon sent SIGINT. The "still running" observations below are historical.

Verdict: **BLOCKED — UNRESOLVED**. The exact Phase 3 primary remains running. No new signal,
Docker mutation, SQL connection, restart, backup or cleanup was performed. Gate 3 is not complete.
Branch Fase_3; HEAD ead09aeda49f031dd3aa6e58ff2a3fc91f68425b. Prior pending incident reports
were preserved; only the scoped corrections and evidence below were added.

## Authenticated observations

Target e2b6f82f39e85025fafcbf9aac0e84d5543eb4632113d978b610a1fabe3fae50,
dbresilience_phase3_pitr-primary-1. Docker was active in default context with the enrolled daemon.
The approved image, exact native configuration, mounts, labels, restart policy and loopback
55435 publication were checked using root-peer bounded GET requests. Two independently fetched
state/process/log/stats/volume observations confirm the same running PostgreSQL main process,
RestartCount=0, OOMKilled=false and no FinishedAt. ExitCode=0 while running is not an exit result.
The three historical labs remain exited; Oracle/unrelated resources and all volume identities
match the original pre-bootstrap inventory. The corrected own-network guard passes real observations.

Creation/start/shutdown/HOLD records were authenticated against the pinned completed Stage C
manifest. Its signed transition reservation, original control fingerprints and approved plan
binding were verified using the private enrollment key. No operator JSON alone grants authority.
Original HOLD, old permit, failed-attempt HOLD and new consumed permit remain untouched.

Read-only resource snapshots show about 21.53 GiB free, a primary-volume footprint of
82393400 bytes, unused recovery volume and zero repository/archive bytes. One sample showed
142618624 bytes container memory and ten processes. Actual per-directory pg_wal size and generated
WAL counters are NOT VERIFIED: Docker volume size is not substituted for either metric. Bounded
logs continue showing archive-command exit 78; Gate 4 remains held. No WAL was deleted.

## Shutdown evidence and limits

The original start returned HTTP 204 at 02:38:43.062276 UTC. Readiness failed at 02:38:43.140538;
the owned stop request was recorded at 02:38:43.187495, before initdb completion. Native HTTP
shutdown success/rejection is absent; the client returned NativeUnknown after 30 seconds.
Logs show a temporary Unix-socket PostgreSQL server starting at 02:38:44.273 and shutting down
at 02:38:47.659, then the final server becoming ready at 02:38:47.780. The later process tree
contains the final postgres main process, not the initial shell/initdb process. The exact tree
at signal submission was not captured. Request recording does not establish delivery to any
particular PostgreSQL process. The temporary shutdown is consistent with entrypoint initialization;
it cannot be attributed to the controller signal or counted as final cleanup.

[Docker stop documentation](https://docs.docker.com/reference/cli/docker/container/stop/)
specifies indefinite daemon waiting for timeout -1. The
[upstream Moby implementation](https://github.com/moby/moby/blob/master/daemon/stop.go) explicitly
detaches stop cancellation from client cancellation. That upstream source is supporting design
evidence, not a verified source match for the installed 29.9.2 binary. Inspect reports running
state, not completion of a specific stop HTTP handler. These observations cannot rule out an
outstanding daemon stop wait. No diagnostic field or independent completion receipt establishes
its termination. Recovery C therefore refuses to issue a second stop.

## SQL investigation

No original sanitized driver message or SQLSTATE was retained in Stage C; only
bootstrap_authentication_or_transport_failed exists. The refusal predates final TCP server
readiness. Startup timing, early disconnect or transport classification are plausible; a bad
password, missing role/database or privilege defect is not established. The source accepts
57P03 or one specific refused-connection text as startup pending and rejects other OperationalError
variants. Existing SCRAM HBA, peer mapping and loopback publication were reviewed, not changed.
An init/ready log is not authenticated SQL. The system identifier/marker was never verified, so
the requested independent server-identity condition for additional SQL cannot be guaranteed;
no SQL connection was opened. New diagnostic evidence records only bounded SQLSTATE/category
and suppressed message, with unique filenames per attempt. Retry classification is unchanged.

## Scoped network correction

The actual own network differs only by its owned endpoint and Status.IPAM counters:
IPsInUse 3 -> 4 and DynamicIPsAvailable 253 -> 252. The correction allows exactly one owned
IPv4 endpoint and that corresponding +1/-1 allocation delta. Status schema/subnet/key sets
and integer types are strict; all remaining network fields compare exactly. Foreign endpoints,
identity, subnet/gateway, labels, options/security or inconsistent counters still fail. No network
is recreated or changed. This fixes preservation observation only, not SQL readiness or shutdown.

## Recovery C preparation boundary

New recovery_c.py authenticates the incident and assesses independent samples; its reader
rejects every mutating method before connection. The supported phase3_recovery_c.py has no
execution flag, consumes no human grant and opens no SQL. execute_recovery_c unconditionally
refuses unresolved operations. It does not rearm the old owned grant. A genuine already-exited
primary can be reported stopped by two consistent native samples; that alone cannot complete
Gate 3 or prove authenticated SQL. Mock stopped/delayed/replaced/reused-grant cases are not
claims that the real primary stopped.

The current proposal hash binds the exact ID, source/Git fingerprint, authenticated incident
and both observations. Its request is a review template only; execution_authorized=false and
prior_daemon_stop_completion=NOT ESTABLISHED. No safe independent stop path has been justified.
First obtain a manually reviewed daemon/runtime reconciliation. If the old wait cannot be
resolved, an independently designed PostgreSQL-native shutdown with verified postmaster identity
would need new authorization and narrow supervision. No docker exec, host PID signal, second
Docker stop or such alternative was implemented/executed here. Human approval alone cannot
clear the unresolved-operation guard; no override exists.

## Validation and evidence

Fresh safe unit suite: **1344 passed in 4.41s**, zero failed/skipped, adding 25 cases. Focused
bootstrap/Recovery C passed 154 before the final reader-route case was added; the complete final
suite includes it. Cases cover running/stopped samples, replacement/daemon/restart drift,
unknown/delayed/expired/consumed authorization refusal, repeated stop refusal, mutating transport
denial and strict network transitions. Existing mount, PGDATA, ownership and approval tests pass.
Ruff lint/format and safe syntax/JSON/dependency/link/privacy/Git checks are recorded in the
[evidence index](../../evidence/phase3b-recovery-c/README.md). Initial lint diagnostics are retained.
All historical evidence remains unchanged. Raw snapshots, logs, process IDs, private receipts,
timestamps and failed/blocked diagnostic attempts remain under .local/ with restricted permissions.
No staging, commit, push, merge or later-phase work occurred.

Current non-executable proposal SHA-256: fa6cc9e5bc6ed566f7572141ed1674101c069dac899db01c8ec71180c8c1232d.
A bounded current-boot Docker journal read returned 25 records without evidence of stop-handler completion.
