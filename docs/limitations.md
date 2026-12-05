# Known limitations and boundaries

## Current Phase 3 boundary

Phase 3A is prepared; Phase 3B remains in development. The gated controller was retired on
2026-12-05 ([archive](archive/phase3/README.md)); a simpler controller in a new Compose project is planned. The [Stage C attempt](archive/phase3/phase3b-gate3-stage-c-report.md)
really initialized and started PostgreSQL 18.6 but failed authenticated SQL readiness. Its own
SIGINT stop request never took effect. The [Recovery C closure](archive/phase3/phase3b-recovery-c-closure.md)
(2026-12-05, read-only) shows that the primary shut down cleanly (exit 0, shutdown checkpoint)
on 2026-10-29 05:58 UTC. This happened during a host poweroff, when the Docker daemon sent
SIGINT. The shutdown is therefore resolved; Gate 3 remains INCOMPLETE. Initialized PGDATA
must be preserved and not reinitialized.

The original driver message/SQLSTATE was not retained. The probable cause is that Docker's
published port accepted and closed TCP connections before PostgreSQL listened, and the
controller classified that as an authentication or transport failure. This is not
established. Cluster system identifier, roles/privileges, marker, effective SQL settings and
financial catalog acceptance remain NOT VERIFIED. No successful 300-second monitor or complete
WAL measurement series exists.

That Stage C lab is superseded. Real archiving, BK-01, PITR-01, PITR-02 and a visible
archive failure were verified once in the separate `dbresilience_pitr` lab on 2026-12-05
([backup and PITR](backup-and-pitr.md)), with limits:

- RPO/RTO are single observations on one host.
- Promotion/timeline switch and `time`/`lsn` targets are NOT VERIFIED.
- A hot-standby recovery can briefly accept read-only connections before failing on missing
  WAL.

For the Stage C lab, Gate 4 remains locked and its local WAL measurements remain NOT
VERIFIED. WAL can accumulate without successful archiving; duration
and max_wal_size are not hard storage limits. Storage admission remains 15 GiB, with the
additional 18 GiB pre-start requirement for Stage C and the existing 3 GiB hard stop. Capacity
samples are not reservations. Repository/archive volumes share the host failure domain;
there is no off-host copy or independent disk-failure protection.

Historical reports retain their checkpoint scope: [Phase 3A remediation](archive/phase3/phase3a-remediation.md),
[runtime preparation](archive/phase3/phase3b-runtime-preparation.md), [verified image build](archive/phase3/phase3b-gate1-report.md),
[Gate 2 provisioning](archive/phase3/phase3b-gate2-report.md), [first Gate 3 attempt](archive/phase3/phase3b-gate3-report.md),
[mount correction](archive/phase3/phase3b-mount-remediation.md), [Recovery B execution](archive/phase3/phase3b-recovery-b-execution.md)
and [post-recovery preparation](archive/phase3/phase3b-post-recovery-bootstrap.md). Their earlier unused-volume,
no-start and not-run statements do not describe the later Stage C incident. The nftables
screenshot is visual evidence, not a complete parsed ruleset or connectivity test. TOCTOU,
Docker administrator trust, kernel/filesystem I/O and monitoring gaps remain outside hard guarantees.

The [documentation/privacy audit](documentation-review.md) found historical session and
conversational material still reachable in Git, despite its absence from HEAD. Publication
privacy needs a separate decision; no history rewrite or credential rotation occurred.

## Phase 1 and Phase 2 limits

- This is a trusted local synthetic lab, not a banking system or production deployment.
- Phase 2 uses a separate PostgreSQL instance and volume. No HA, backup/PITR, replication,
  API server or web application is implemented.
- Normal restart and authorized process/container termination were tested. Physical power
  loss, storage corruption, host failure and real server-to-driver COMMIT ACK loss were not.
- COMMIT classification has driver-double unit coverage. CR-03 additionally terminates a
  real client after the driver received ACK and before caller delivery; it proves caller
  uncertainty and same-UUID reconciliation, not interrupted-network COMMIT delivery.
- Phase 2 WAL counters are cluster-wide, possibly delayed/reset, and not exact per-transfer
  measurements. `pg_waldump` availability/version was checked; live record dumping was not run.
- Both protected Phase 1 labs were already stopped at Phase 2 preflight. Container state,
  IDs, timestamps, mounts and volume metadata remained exactly unchanged. Their SQL data
  was not reread; no claim of a new before/after SQL comparison is made.
- Crash workload runs use two workers, 22 initial requests and observed pre-COMMIT barriers.
  They are bounded correctness experiments, not sustained throughput or production stress
  benchmarks. Container SIGKILL retains host kernel caches and storage availability.
- The lock covers Linux x86_64/CPython 3.14 wheels. Package metadata allows Python 3.12+;
  Python 3.12/3.13 and other platforms have not been executed or hash-locked here.
  Python 3.12 also needs the unpinned conditional typing-extensions dependency. The
  quickstart explicitly selects Python 3.14; broader reproducibility remains partial.
- Integrity scans all lab accounts/transfers/ledger; this is not a large-scale workload
  benchmark. Concurrency tests combine bounded eight-thread workloads and two-requester
  scenarios that observe actual advisory/account contention, not arbitrary load.
- Cross-row ledger completeness is enforced by application protocol and detected by audit,
  not by deferred SQL triggers. A compromised app credential can bypass Python DML rules.
- The private config contains bootstrap credentials on the trusted developer host.
  Docker administrators can read container environment secrets. SCRAM is configured;
  PostgreSQL traffic is local, without a configured TLS/certificate deployment.
- The bridge permits egress and host access; it is not an egress-isolated network.
- The healthcheck alone does not prove schema or application-password correctness.
  TCP probing excludes the socket-only bootstrap server. The later fresh-install validation
  exercised bootstrap using a new independent volume; the original cluster and volume were retained.
- Seeding is fixed to ten accounts and does not reset balances or historical transfers.
  There are no deposit/withdrawal operations or production schema migration framework.
- Integration tests require exclusive access to dbresilience_test and briefly affect both
  databases during server restart. They do not run safely as simultaneous independent suites.
- `confirmed_at` is transaction start time; it is not an exact commit timestamp.
- First integration attempt: 26 setup errors; preserved sanitized evidence. Credential
  fragment exposure was corrected and the affected password rotated. Do not call that run green.
- The Phase 1 baseline is commit `0aedb1d434a8baf758afb3ae978f1eb03b1b8128` in the private
  development history; this public repository starts from a later single snapshot. Initial execution records describe older uninitialized
  states. Historical selection lists and manifests are not inventories of the current tree.
  Locally retained workflow documents remain in the original commit history; excluding them
  from the current index does not erase that history.
- Current requirements are in the [technical specification](technical-specification.md);
  use the README prerequisites and current manifest for public-checkout verification.
- The repository is licensed under [MIT](../LICENSE).
- Fresh PostgreSQL bootstrap uses the existing verified Python 3.14 environment; a new Python
  installation or clean-host package installation was not performed. The parallel validator
  requires the original lab for protected before/after comparisons and refuses resource reuse.

Phases 1 and 2 are implemented with the limits above. The Phase 2 baseline is published on
`Fase_2`; the reviewed standalone runtime harness is published at
`52e7cf985fda7a1da9737cce721743adbd25d98b`. Closure documentation was published at
`3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`. The [audit remediation](phase2-audit-remediation.md)
starts from that unchanged HEAD; its working-tree changes require separate Git approval.
Stage 3A authorizes the architecture and safe foundations described above. Phase 3 and 4
runtime operations and the Phase 5 publication ran on 2026-12-05 with explicit operator
authorization.

Phase 5: the static portfolio is built in `portfolio/` and the repository is licensed under
MIT. The public repository is a single-commit snapshot; the earlier development history,
which includes a file with personal data, stays private. On 2026-12-05 the fresh
Phase 1 lab and the Stage C container, network and image were removed; the Stage C volumes
remain. The site is deployed on Cloudflare Pages at <https://dbresilience.pages.dev>,
rebuilt from `main` on every push. It is static: it shows recorded results and runs no
PostgreSQL, so nothing on it is live telemetry. `portfolio/public/_headers` sets a strict
Content-Security-Policy (self-hosted scripts, styles and fonts only; no framing).

The results JSON reproduces the documented verdicts; it does not add new measurements.

Phase 4 limits ([replication and failover](replication-and-failover.md#not-verified)):

- REPL-01–03 ran once each; the 0-loss RPO is one observation under asynchronous
  replication.
- RTO excludes failure detection.
- Old-primary reintegration (`pg_rewind`), synchronous replication and real network
  partitions are NOT VERIFIED.


The Phase 2 bootstrap deliberately refuses resource/credential reuse and requires the two
protected local configurations to compare secret independence. It is not a general deployment
manager. Identity enrollment is trusted local metadata, not protection against a hostile
Docker administrator. Failed bootstrap/recovery requires inspection; no automated deletion,
recreation or data reset is attempted. The evidence recorder redacts known local secret
prefixes and personal checkout paths; it is not a general-purpose sensitive-data classifier.


## Corrective validation limits

At the seven-finding corrective checkpoint, full corrected-runtime acceptance remained
pending external review and authorized integration. That historical verification
covers CPython 3.14.8 and the installed psycopg 3.3.6 wait interfaces. The new Linux descriptor,
subprocess and IPC path was not exercised against PostgreSQL. The sandbox denied a local
socket send; final IPC tests use fakes. No additional SIGKILL or other container operation ran.

Compose preflight intentionally accepts only its approved rendered model and narrowly defined
inert defaults. A new Compose representation is rejected until reviewed, even if it would be
benign. A real fresh startup was not run and the existing experiment cluster was not recreated.
Application deadlines bound supported waits and reject late results; they are not kernel-level
hard real-time guarantees for process creation, filesystem I/O or host failure.

Incomplete evidence requires preservation and manual inspection, not in-place finalization
or fault retry. A complete published result can survive an error removing its temporary
file; validate its manifest and keep the original diagnostic. Historical schema-version-1
records retain their old observer labels and are not silently upgraded to schema version 2.
The historical Phase 2 public checksum list applies to the published baseline, not subsequent
source corrections; new corrective evidence has its own checksums and provenance.

## Standalone runtime harness corrections

Gate A/B later established real native connection/IPC behavior and 41 financial regressions
plus WAL-01/CR-01/CR-03 in private evidence. They did not execute the new standalone forced
timeout/unresponsive-helper harness. T-01 through T-04 have isolated corrective coverage;
the subsequent single authorized real run passed on 2026-10-26 UTC. See
[closure](phase2-closure.md) for actual observations and remaining validation boundaries.

The accepted scheduling allowances (SQL 25ms, IPC 10ms, cleanup 50ms) are explicit policy,
not host performance measurements. Overloaded scheduling may make a valid implementation
inconclusive; a late observation cannot pass. No hard real-time claim covers process creation,
filesystem I/O, suspended scheduling or kernel failure.

Timeout attribution uses psycopg 3.3.6's internal wait-timeout type or a verified project
controller traceback. An unknown version/type, generic disconnect or server cancellation
is not silently accepted. The real run observed `_WaitTimeout`, timely completion, closed
connection and disappearance of the original PID/start-time backend. This one sample is not
a scheduling benchmark or proof for unobserved driver errors. Identity checks use the workload
session and a privileged witness for application
backends; concurrent hostile host administration cannot be made atomic across Docker/SQL.
No weaker fallback or additional application privilege is introduced.

Signal scope includes the finite helper and already-owned diagnostic Git/Docker CLI children
on supervision timeout. It never includes PostgreSQL, a Docker container, unrelated PIDs or
process groups. This full scope must be reviewed before execution. Existing Popen semantics
mitigate PID reuse but are not pidfd-based protection against a hostile administrator/reaper.

The four server SIGKILL recovery cycles remain historical pre-correction evidence. No new
crash path was executed after final runtime changes. Unconditional acceptance of that revised
path requires a fresh target-specific crash authorization and external review; this closure
is PASS WITH DOCUMENTED LIMITATIONS, not an unconditional crash-runtime requalification.
The corrected Compose model passed actual renderer validation, but fresh startup with the
corrected bootstrap was NOT RUN. Existing resources were deliberately retained.

CR-LOAD verifies concurrent open transactions and acknowledged commits within historical
evidence. Both workers wait before COMMIT when the fault is requested. Continuous transaction
arrival and COMMIT activity during failure are **NOT VERIFIED**, independently of the
unexecuted corrected crash runtime. The [sustained-load proposal](phase2-sustained-load-proposal.md)
is a non-executed design, not another implemented or accepted capability.
