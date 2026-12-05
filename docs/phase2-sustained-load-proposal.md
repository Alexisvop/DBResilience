# Proposed sustained-load crash test

Status: **DESIGN ONLY / NOT EXECUTED**. This proposal addresses the sustained-load
requirement in the [technical specification](technical-specification.md). It adds no
executable scenario and grants no permission to create resources, write data or inject faults.
Existing CR-LOAD behavior and its historical evidence remain unchanged.

## Existing evidence and missing observation

CR-LOAD has two workers, ten acknowledged requests per worker and one final open transaction
per worker. Both workers wait before COMMIT while the supervisor captures state and requests
the crash. It verifies concurrent open transactions and previously acknowledged commits in
the historical runs. It does not establish continuous arrival or COMMIT activity at failure.
The corrected crash runtime has not been executed. Neither observation is promoted to PASS.

## Isolation and authorization prerequisites

- Use only synthetic data in the exact verified Phase 2 laboratory: project
  `dbresilience_phase2_crash`, service `postgres`, loopback port 55434, dedicated
  `dbresilience_phase2_crash_pgdata` volume and `dbresilience_phase2_crash_lab` network.
- Revalidate the complete enrolled container ID, cluster ID, image digest, volume creation
  identity, mounts, labels, network, database marker, phase, roles and durability settings.
  Read the required settings on workload connections. Require fsync, synchronous_commit and
  full_page_writes on. Reject unexpected resources and both protected Phase 1 laboratories.
- Existing state must be captured and retained. Do not reset application data or recreate the
  enrolled cluster. A different disposable laboratory requires a separate reviewed target
  model and bootstrap authorization; this proposal does not extend the current allowlist.
- Obtain explicit approval for the full container/cluster IDs, selected database, synthetic
  writes, worker/request limits, exact number of kill/recovery cycles and owned-client signal
  cleanup scope. Approval must include the same-container recovery start and evidence capture.
  A bootstrap qualification is a separate experiment and must not replace existing resources.
- Review the complete implementation and dry-run before any execution. Do not turn this
  document into an automatic runner or add it to ordinary pytest discovery.

## Workload and real synchronization

Proposed new scenario identifier: `CR-SUSTAINED`, subject to review. Keep CR-LOAD semantics
stable. Use a fixed amount seed, run-scoped UUIDs, integer cents, a reviewed finite request
limit (initial proposal: 1,000 requests total), two workers and a 30-second traffic limit.
Use disjoint account pairs and alternating directions to prevent predictable exhaustion;
shared-account contention remains separately covered by Phase 1 tests.

Each owned worker authenticates, proves readiness over bounded IPC and waits on a start
barrier. Releasing that barrier begins a continuous bounded loop through the production
transfer protocol. There is no collective pre-COMMIT barrier after traffic starts. Every
worker must continue producing requests until failure is confirmed or its budget expires.

Before each request, record UUID, immutable payload, worker/sequence and monotonic/UTC time.
Instrument the COMMIT call passively: record entry into the driver call and return/error
without delaying it. Call entry alone is not proof of delivery to PostgreSQL. Record actual
driver ACK separately from successful result delivery to the supervisor. Drain worker events
continuously with bounded IPC and retain worker-local records to expose delivery gaps.

The fault controller must wait for observed progress from both workers and advancing ACK
sequences, not a sleep or merely the fact that threads started. A separately authenticated
observer records workload backend PID/start/database fingerprints and server transaction/query
states while workers continue. It must not take account locks to establish readiness.

Define the failure window as the monotonic interval from immediately before the authorized
kill command to confirmation of its return and observed target state. Retain last workload
events before that window and outcomes after it. Require observed ongoing request/COMMIT
progress leading into the window, attempts overlapping it, and server observations of active
workload transactions near the request. If scheduling, missing events or early workload
completion prevents those observations, classify the sustained-load criterion INCONCLUSIVE.
Do not claim exact microsecond overlap from a sampled pg_stat_activity row alone.

## UUID and outcome accounting

The supervisor must retain the set of all dispatched UUIDs and payloads before dispatch.
For each UUID record attempted work, pre-COMMIT failure, COMMIT call observation, driver ACK,
supervisor receipt and failure-window relation. Preserve independent worker and supervisor
knowledge. An ACK conclusively received before the fault establishes an acknowledged commit.
An unobserved result, worker timeout or connection failure during COMMIT remains uncertain.

Resolve any ACK timing ambiguity conservatively using both clocks, event sequences and the
command window. Do not call a client-classified unknown a proven lost server ACK. A driver
ACK with a lost supervisor response remains a different case. Preserve incomplete event
streams instead of assuming an absent ACK proves rollback.

## Recovery and reconciliation

After the authorized fault, stop dispatching new work and perform bounded owned-client
cleanup. Revalidate the same immutable target and volume before the approved recovery start.
Wait for health and authenticated cluster identity, capture recovery logs, then take a
consistent full snapshot **before** retries. Do not recreate a resource to make recovery pass.

Require every acknowledged pre-failure UUID and payload to survive. Preserve all pre-existing
financial history. Additional committed UUIDs must belong to recorded attempts with matching
payloads; an uncertain request may legitimately already be committed. Unlike gated CR-LOAD,
the recovered state need not equal an earlier snapshot while traffic was still running.

Reconcile each uncertain request with its original UUID and identical parameters. A one-time
missing-row observation does not prove rollback. Same-UUID retry must serialize with any
remaining original transaction and either replay or commit once. Verify no duplicate debit,
no unexplained UUID, exact two-leg ledger, account reconciliation, nonnegative balances and
conserved total using an independent reference model. Record outcomes before and after retry.

## Failure policy and retained evidence

Use monotonic operation, IPC, SQL and cleanup budgets. Only verified owned client processes
may receive approved cleanup signals; no arbitrary PID or process-group signal is permitted.
The server fault uses only the revalidated full container ID. Never signal the host server,
disable fsync, remove a volume, reset financial tables or automatically repeat a failed cycle.
On identity mismatch, missing evidence, deadline expiry or incomplete cleanup, preserve the
run and stop for review. Any later recovery action needs its original or separate authority.

Retain initial identity/configuration/source hashes, seed, all UUID payloads, monotonic/UTC
events, command request/completion, ACK classifications, server activity observations,
before/recovered/reconciled snapshots, WAL samples, recovery logs and exact invariant results.
Publish completion only after cleanup, artifact validation and hashes, with a new run ID and
explicit passed/failed/inconclusive status. Keep private raw data and sanitized derivatives
separate. Do not infer power-loss resilience, storage-failure tolerance, throughput or a full
RTO/RPO from this process/container experiment.
