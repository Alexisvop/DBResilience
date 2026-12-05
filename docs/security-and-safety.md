# Security and operational safety

## Current Phase 3 operational boundary

The gated Phase 3B controller (signed reservations, HMAC permits, TTY challenges, Recovery
B/C) was retired on 2026-12-05. It is preserved in the private development history (tag `phase3-gated-controller`) and the
[Phase 3 archive](archive/phase3/README.md). The Stage C primary stopped cleanly (exit 0
during a host poweroff); its container, network and image were removed on 2026-12-05. Its
volumes `dbresilience_phase3_pitr_*` are retained and must not be reused or reinitialized.

The Phase 3 controller `scripts/run_pitr.py` (Milestone 2, see
[backup and PITR](backup-and-pitr.md#controller-milestone-2)) implements the specification's
safety requirements:

- verified Compose project, labels and volume identities before any action;
- separate primary, repository and restore storage;
- empty restore targets;
- no backup deletion and no global Docker cleanup;
- dry-run by default and operator confirmation before destructive steps;
- visible archive failure, never a fake `archive_command` success.

Implemented in `compose.pitr.yaml` (2026-12-05): loopback-only ports 55437/55438, no host
bind mounts (configuration baked into the image), an allowlist `.dockerignore` that keeps
`.env`/`.local/` out of the build context, a socket peer map limited to the container's
`postgres` OS user, SCRAM for every TCP login, and a recovery service that cannot run
initdb. See [backup and PITR](backup-and-pitr.md).

Run records under `.local/pitr/runs/` (directory 0700, files 0600, gitignored) never
contain raw `docker inspect` output. During the first Milestone 2 run, inspect output was
logged, and with it the container environment (both lab passwords and the lab token). The
values were redacted from those private logs, the logger was changed, and a test was added.
No published file contained them, and they are local synthetic-lab credentials.

Phase 4 (`compose.repl.yaml`): replication is accepted only from the standby's fixed
address (`172.30.4.3/32`, SCRAM). The `replicator` role cannot log into normal databases.
The standby's replication password is kept in a 0600 passfile, outside `postgresql.auto.conf`
(checked on the running standby). Promotion has a single guarded path that requires
fencing. After a failover, the controller refuses to restart the old primary. See
[replication and failover](replication-and-failover.md).

Secret scanning runs in CI (gitleaks 8.30.1: pinned binary, verified SHA-256) on every
pull request and push to `main`, over the Git history and the checked-out tree. Reviewed
false positives are listed in `.gitleaksignore`. Locally, `scripts/check_secrets.py
--env-file .local/pitr/.env --env-file .local/repl/.env` also checks every deliverable
file for the exact local credentials.

Lesson from Stage C: no SQL connection before the container healthcheck is healthy, and no
stop request during image initialization. A stop sent then can be discarded by PID 1, and
`t=-1` prevents escalation.

## Secret scanning

On 2026-12-05, gitleaks 8.30.1 scanned all 19 reachable commits and the working tree. All five
history findings are reviewed false positives (SHA-256 hashes and prose), listed by
fingerprint in `.gitleaksignore`; a rescan reports no leaks. Working-tree findings are confined
to gitignored private files (`.env`, `.local/`). A `git grep` across every revision for the 13
real lab credential/marker values found no match. See the
[summary](evidence/phase3b-recovery-c-closure/gitleaks-summary.json). `scripts/check_secrets.py`
remains the in-repository check.

## Phase 3 control history

_Historical: describes the retired gated controller; see the [Phase 3 archive](archive/phase3/README.md)._

The [Recovery B controller](archive/phase3/phase3b-recovery-b.md) restricts retirement to one complete ID and
DELETE path with v=false, force=false, link=false and no extra parameters/body. Its
[authorized execution](archive/phase3/phase3b-recovery-b-execution.md) confirmed HTTP 204 and target absence,
preserving volumes, network, image and credentials. Its signed resolution explicitly withheld
bootstrap authority. The [post-recovery transition](archive/phase3/phase3b-post-recovery-bootstrap.md) later
required a separate one-use bootstrap grant and versioned permit, preserving the original HOLD
and expired permit. Stage C consumed that new grant; neither authorization can be replayed.
Concurrent Docker administrator/TOCTOU limits remain: these guards prevent accidental targeting,
not hostile host control.

The [mount remediation](archive/phase3/phase3b-mount-remediation.md) distinguishes omitted false from explicit
null/non-Boolean values only for approved writable volumes. Private binds require literal
ReadOnly=True and RW=False. Duplicate/incomplete mounts fail closed. Native validation does
not grant execution: the original HOLD, expired permit and one-use approval rules remain.
No Docker resource or existing private control file was modified by this correction.

The [first Gate 3 attempt](archive/phase3/phase3b-gate3-report.md) stopped before startup after a mount
serialization mismatch. Its never-started container was subsequently retired by Recovery B;
its historical HOLD and permit remain evidence. Owned bootstrap cleanup permits SIGINT with
Docker timeout=-1 and no SIGKILL escalation; Stage C demonstrates that request submission and
client deadlines do not prove PostgreSQL termination.

The [Gate 3 preparation](archive/phase3/phase3b-gate3-preparation.md) adds a separate one-use interactive
bootstrap grant tied to fresh authenticated resources, source/Git hashes and Gate 2 HMAC.
Default Compose and planner locks are preserved. Only the owned new primary may be created
and started after a fresh human approval; Stage C used that scoped path. Root permission setup
transitions through the official entrypoint to OS postgres. Secrets use private read-only sources and
tmpfs copies, never Docker environment passwords. A Gate 4 archive permit is absent, so
the archive wrapper fails visibly and retains WAL. Finite monitoring/HOLD cannot stop WAL
growth or replace an attended operator. The preparation report itself executed no bootstrap;
the later Stage C attempt is recorded separately above.

Phase 3 [runtime preparation](archive/phase3/phase3b-runtime-preparation.md) keeps both execution locks.
Fresh Docker observations and the future read-only SQL identity cannot grant authorization.
Mutating commands are absent from the supervisor allowlist; unknown completion requires an
operator hold. No real credential is read or changed in these checks.

The [Phase 3A remediation](archive/phase3/phase3a-remediation.md) closes A3-01 through A3-05 with safe
regressions. Credential reads use pinned parent descriptors, nonblocking/no-follow opening,
regular-file/ownership/link/mode checks and bounded input. Invalid metadata, changing probe
iterables, public PGDATA modes and invalid timeline IDs fail closed. No runtime lock is removed.

Phase 3A's [restore safety contract](phase3-architecture.md#restore-safety-contract) and
[private configuration policy](phase3-architecture.md#private-configuration-failures-and-cleanup)
add isolated planning guards and execution locks. Temporary fixtures verify these contracts;
no live restore authorization exists. The separate Gate 2 adapter is limited to provisioning;
it cannot operate a database. Phase 1/2 protections remain.

Only synthetic owner labels, integer balances and UUIDs are used. No other project code
or database contents are imported. The lab sends no financial data to external application services.
Package/image retrieval uses official PyPI/Docker Hub over their normal authenticated TLS
transport. Wheels were inspected for archive paths, metadata, hooks and entry points before
installation. `requirements.lock` pins every installed dependency and wheel SHA-256 for
Linux CPython 3.14. Hashes verify the selected artifacts, not independent publisher identity.

`.env` is generated with exclusive creation and mode 0600. Loading rejects symlinks,
non-regular files, foreign ownership, public permissions and malformed configuration.
Secrets are random 64-character hexadecimal strings. No shell is used to evaluate them.
The dataclass repr excludes passwords and marker. Connection failure diagnostics suppress
the driver's password-bearing traceback. The CLI never prints raw driver diagnostics.

The first failed integration run revealed that pytest's default traceback can print a
fragment of a driver's conninfo password argument. Its stored log was sanitized and the
application credential rotated immediately. The replacement exception and regression test
prevent that known connection-failure leak. No unredacted credential is retained in the
deliverable logs. The scanner checks current secret values and their 16-character prefixes;
it does not replace a complete credential audit.

Do not print expanded Compose configuration, `docker inspect` environment arrays, `.env`
or raw DSNs. Docker administrators can inspect container environment secrets and read
database files. This is a trusted local lab, not a multi-tenant secret manager. CLI commands
load the local configuration containing both application and bootstrap credentials, but
normal operations only connect using the restricted application role.

`dbresilience_app` has CONNECT and schema USAGE, read access to lab tables, INSERT on
transfers/ledger, UPDATE only on current balance/update timestamp, and EXECUTE on the fixed
seed function. It cannot DELETE, TRUNCATE, change initial balances/metadata, create schema,
create roles/databases, alter tables or assume the NOLOGIN owner role. No superuser,
replication or bypass-RLS privileges are granted. The seed SECURITY DEFINER function has
a fixed safe search path and no dynamic SQL; PUBLIC execution is revoked.

SCRAM-SHA-256 protects both host and local socket connections. The only published address
is 127.0.0.1. The application also pins libpq `hostaddr` to loopback so a `PGHOSTADDR`
environment variable cannot redirect it. A bridge network permits egress and access from
the host/other explicitly attached containers. There is no claim of host-root isolation.

Before test resets or normal restart, guards require exactly one container, expected Compose
project/service/scope labels, immutable image, loopback port and named volume. Every connection
checks project, phase, per-installation private token and actual database name. Resets are
restricted to `dbresilience_test`; marker and schema ownership are not reset. Guards prevent
accidental targeting, not attacks by someone who controls Docker or the admin password.
Independent installations use an explicitly selected private `DBR_ENV_FILE` and validated
`DBR_PROJECT`; missing project configuration preserves the original default. Expected volume
name is derived from the project, never discovered and accepted blindly. Volume project,
logical-volume and Phase 1 labels are checked in addition to the container's mount and labels.
Fresh bootstrap SQL stores the selected project; old default-lab metadata remains compatible
without migration. Bootstrap role/database names remain fixed inside separate clusters.
The fixture also verifies the connection's actual database, user, numeric host address and
port before yielding the test configuration. Admin reset checks verify the actual test
database and admin role again. The restart skip marker is evaluated before all database
fixtures; selecting only an opted-out restart test does not reset either database.

Corrective integrity violations exist only in session-local temporary tables and disappear
when their connection closes. Persistent schema constraints are never removed for testing.
Integration still resets the exclusive synthetic test tables and requires authorization for
their replacement; normal restart temporarily interrupts both databases.

The normal restart uses `stop --timeout -1` and a healthchecked startup. No volume is removed.
The healthcheck uses TCP 127.0.0.1:5432 inside the container, excluding the socket-only
initialization server. Application connections authenticate and verify the private marker
separately. Applying a changed healthcheck to an existing container requires an authorized
graceful stop and Compose recreation with the existing named volume, not a fresh database.
For clean reproducibility, a separate new project/port/volume/marker/password set is required.
The fresh validator rejects existing resources before startup, uses `--no-recreate`, and
only stops the independently verified new container. It never updates the original container.
At the Phase 1 checkpoint there was no forced shutdown or crash injection. The separate
Phase 2 controls below now govern those experiments. At that checkpoint there was no custom
WAL, backup or replication implementation; current Phase 3A planning is described above.
The one network correction used project-scoped Compose down without the volume flag and
preserved the cluster's volume. Other stopped containers and the unrelated Oracle volume
were inspected read-only and left alone.

Host `pip` and `psql` are optional here: ensurepip bootstrapped pip inside `.venv`, and the
official container supplies psql. If they are desired on Arch, the minimal package names
are `python-pip` and `postgresql-libs` respectively; the latter's client is confirmed by the
[official file list](https://archlinux.org/packages/extra/x86_64/postgresql-libs/files/).
After approval, an administrator can use `sudo pacman -Syu --needed python-pip postgresql-libs`.
This refreshes/upgrades system packages; it was not run.

If Docker/Python/Git are absent, the corresponding Arch packages are `docker`,
`docker-compose`, `python`, `git`. Installing packages and enabling the Docker service
(`sudo systemctl enable --now docker`) alter the host and require separate review/approval.
Do not add a user to the Docker group automatically: it effectively grants root-level
host privileges. This host already had working daemon access and group membership.

## Repository and evidence boundaries

The [documentation/privacy audit](documentation-review.md) covers the working tree and all
locally reachable Git revisions. The current tree has no identified session transcript or
live-secret match, but earlier commits retain a session transcript, conversational requirements
and author identity metadata. Removing a file from HEAD or adding an ignore rule does not
remove those historical contents. Review repository visibility and historical privacy before
publication; any history rewrite requires separate approval. Pattern scanning cannot certify
the absence of unknown, encoded or previously revoked secrets.

The initial execution directory had empty/invalid Git metadata. It was subsequently
initialized after checking the directory and parent repository boundaries. Author identity
is configured locally; global settings were not changed. The published Phase 1 baseline is
commit `0aedb1d434a8baf758afb3ae978f1eb03b1b8128` in the private development history; the
public repository starts from a later single snapshot. Earlier execution records retain their historical Git
limitations; they do not describe the later source-control state.

`.gitattributes` exempts only the diagnosed category on exact audited historical paths:
`blank-at-eol` for trailing spaces and, on seven Phase 2 captures, `blank-at-eof` for final
empty lines. This preserves patch context, Markdown hard breaks and terminal bytes. Source,
SQL, tests and ordinary documentation retain their checks; no global setting is changed.
The [current manifest](evidence/phase2-audit-remediation/README.md) covers the remediation
selection. Earlier manifests retain their snapshot meaning and original bytes.

The unchanged local requirements original and superseded workflow reviews are excluded by
exact root-anchored `.gitignore` entries. Public requirements are in the
[technical specification](technical-specification.md). Removing a path from the current
index does not remove its earlier committed contents from Git history; no history rewrite
or credential-removal claim is made by this documentation cleanup.

Historical inputs needing privacy redaction remain unchanged locally and are explicitly
ignored. Byte-identical copies are archived under `.local/privacy-review/`; public derivatives
are separately identified under `docs/evidence/sanitized/`, with source/derivative hashes and
redaction descriptions. JSON and JSONL remain parseable; their derivative status is recorded
in the directory and provenance catalog. Personal project prefixes become relative to the
documented project-root working directory. Non-lab resource names use stable anonymous labels.
No test result is reclassified by sanitization. Public references select the derivatives.
See [evidence provenance](evidence/sanitized/README.md) for transformations, original/derivative
hashes, historical snapshot scope and evidence-retention decisions. No evidence was deleted.


## Phase 2 fault boundary

Only `dbresilience_phase2_crash`, port 55434 and its derived volume/network are accepted.
Phase 2 uses independent private credentials and a phase-2 database marker. The existing
`dbresilience_lab` and `dbresilience_fresh_phase1_20261024` resources are protected (the
latter was removed on 2026-12-05; the guard still refuses that name). Container,
service, project, experiment label, image digest, volume identity/creation time, exact mounts,
loopback publication, network, health/state and enrolled immutable IDs are checked before
faults. Extra matching containers and Docker failures are rejected. No name-based fallback
is allowed after enrollment. No new Docker socket, host PID mode or privileged container exists.

Dry-run is the default injector behavior. Actual execution additionally requires explicit
opt-in and the expected full container/cluster identifiers. The four recorded SIGKILL cycles
were separately authorized for that exact target. Future runs require their own operator
review. Unit tests reject dangerous targets; ordinary pytest skips crash tests before any
configuration/database fixture. Tests never obtain fault permission merely from matching labels.

Only owned spawned client processes exit during CR-01/CR-03. Container recovery starts the
same enrolled ID and existing volume, then verifies authenticated identity and integrity.
Durability checks require fsync, synchronous_commit and full_page_writes on. No WAL files
are manually modified and no resource cleanup is implemented. A trusted Docker administrator
can defeat local guards; these controls prevent accidental targeting, not hostile host control.

Public Phase 2 command outputs are labeled sanitized derivatives. Raw captures stay under
ignored `.local/phase2/commands/`; source and public hashes record provenance. New scenario
JSON is generated from whitelisted observations and synthetic data, not Docker environment
arrays. Per-run source hashes disclose that validation used an uncommitted working tree.


## Phase 2 corrective safeguards

The imported scenario API now rejects unsupported identifiers before resource access and
requires explicit boolean authorization for every destructive branch. The pre-start Compose
validator rejects fields outside the approved model, including extra published ports, mounts,
capabilities/devices, external resources, unsafe namespaces and unexpected environment or
entrypoint policy. Startup reads the validated JSON snapshot, not the mutable source file.
Runtime identity guards remain enabled and compare the final target with the original plan.

AUD-01 also applies exact boolean validation directly in `inject()` before fault planning or
external inspection. Malformed types fail immediately; False plans only and True still
requires the existing complete target checks and final identity revalidation. Direct unit
regressions use spies for planning, Docker, process launch and signals; they inject no fault.

Private bootstrap paths are traversed with owned directory descriptors and `O_NOFOLLOW`.
Existing parents must be owned by the current user and not group/other writable; the final
private directory also rejects group/other access. Pinned inode bindings are rechecked before
exclusive mode-0600 file creation. A symlink, changed parent or existing file fails closed.
These checks prevent accidental path redirection; they do not defeat a hostile same-user
administrator controlling the repository or Docker.

The command recorder sanitizes public argv as structured options/assignments, including
passwords, tokens, DSNs, authentication headers and private paths. Known sensitive argument
values are also removed from captured output. Exact original argv and raw output stay in
ignored private directories with mode 0600. Public metadata documents argument redaction
indices/reasons and derivative hashes. Previous command records are not rewritten. Synthetic
privacy-attack fixtures intentionally contain artificial paths/credentials; they are not real
local identities or secrets. This remains scoped redaction, not universal secret discovery.

The corrective unit suite denies live psycopg generators/connections and infrastructure
subprocesses by default. Docker/driver/process failure cases use spies and mocks; filesystem
attack cases use dedicated temporary directories under `.local/phase2-corrections/`.
No corrective test contacts a real Docker or PostgreSQL resource. Real integration, startup,
restart, data reset and SIGKILL require separate authorization and were not performed.

## Post-reboot runtime validation boundary — 2026-10-26 UTC

The separately authorized [runtime validation](runtime-validation.md) ran once after exact
resource revalidation. Docker was already active. A new explicit approval permitted only
starting the existing enrolled container; no Compose lifecycle operation or replacement
resource was used. PostgreSQL/volume/cluster identity and application/test snapshot hashes
were checked before and after. Both protected Phase 1 labs remained stopped, with identical
metadata; no protected SQL connection was attempted.

The harness uses read-only transactions exclusively in dbresilience_test. Separate approved
preservation SELECTs also read the application database. No financial writes, seed/reset,
server cancellation, PostgreSQL signal, container stop/restart or new crash experiment ran.
The helper exited -9 and was reaped through its original Popen. Its expected parent/nonce,
fixed command, ignored TERM and finite watchdog are checked by the reviewed launch path;
there is no independent syscall signal trace. Existing timeout cleanup may also terminate
its own diagnostic Git/Docker CLI children, never PostgreSQL or a container. No orphaned
experiment child remained. Finite Docker event retention is supplemented by unchanged
container and postmaster start times; it is not an exhaustive host audit.

Raw evidence remains ignored/private. Public closure observations are explicitly whitelisted
derivatives with source hashes and no credentials, enrollment receipt or personal paths.
See [provenance](evidence/phase2-runtime-closure/README.md). Concurrent hostile host
administration remains outside the trust boundary; no safety check was disabled.

## Phase 3B provisioning boundary

The [authorized Gate 2 execution](archive/phase3/phase3b-gate2-report.md) verified new resource identities,
private credential permissions/independence, receipt HMAC and protected resource preservation.
Its explicit subnet is checked against native Docker IPAM and observed host routes before
creation. Unadvertised remote routes and concurrent host administration remain outside that
observation. At that Gate 2 checkpoint no container, PostgreSQL role or database was created.
Later Stage C initialization is described above; authenticated role verification remains unproven.

The [Gate 2 controller](archive/phase3/phase3b-provisioning.md) permits only exact newly approved Phase 3
volume/network creation and private credential enrollment. It defaults to dry-run; a current
interactive single-use grant is additional to explicit human approval. The fixed local
Docker socket requires a root-owned peer. Plans, labels, JSON fixtures, --execute and
environment flags alone cannot authorize mutation. No socket is mounted into a container.
Read-only discovery drops Config.Env before evidence persistence. Unknown completion latches
a persistent hold and never triggers retry or cleanup. Native volume names/creation metadata
and private receipts are not immutable daemon-issued volume IDs. Docker administrators remain
trusted and can race metadata checks. Original PostgreSQL/pgBackRest runtime locks stay active.
