# Architecture

Four independent laboratories, one per phase, share the same pinned PostgreSQL 18.6 image
digest, the same synthetic schema and the same Python package. Each runs as its own
Compose project with its own named volumes, a loopback-only published port, and labels
that the Python controllers validate before acting.

```mermaid
flowchart LR
    subgraph host[Host: Python 3.14, no Docker socket in containers]
        CLI[dbresilience CLI / pytest]
        P2[Phase 2 harness]
        PITR[run_pitr.py]
        REPL[run_repl.py]
    end
    CLI -->|55432| L1[(dbresilience_lab)]
    P2 -->|55434| L2[(dbresilience_phase2_crash)]
    PITR -->|55437 / 55438| L3[(dbresilience_pitr: primary, recovery, repository, archive)]
    REPL -->|55439 / 55440| L4[(dbresilience_repl: primary, standby)]
```

Current status per phase is in the [README](../README.md#status); what is not claimed is in
[limitations](limitations.md). The retired first Phase 3 attempt (Stage C) is described in
the [Phase 3 archive](archive/phase3/README.md); its volumes are kept but not used.

## Phase 1 transaction system

```mermaid
flowchart LR
    CLI[Python CLI / pytest] -->|loopback 55432 + SCRAM| PG[PostgreSQL 18.6]
    PG --> MAIN[(dbresilience)]
    PG --> TEST[(dbresilience_test)]
    PG --> VOL[dbresilience_lab_pgdata]
```

One primary runs in Compose project `dbresilience_lab`. Image:
`postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc`.
This digest was returned by the official Docker Hub pull, not invented. Docker verifies
content digests during image retrieval; this is not an independent publisher-signature audit.
The actual binary reports PostgreSQL 18.6 (Debian 18.6-1.pgdg12+2), amd64.

The named volume is mounted at `/var/lib/postgresql`, containing version-specific
`18/docker`. This agrees with the inspected image metadata and the
[official Dockerfile](https://github.com/docker-library/postgres/blob/master/18/bookworm/Dockerfile).
Initialization SQL and the bootstrap shell script are read-only bind mounts.

The dedicated bridge network isolates container membership. The published host address
is explicitly `127.0.0.1`; it is configurable only by port. An initial `internal: true`
network did not publish the port on this Docker installation. It was replaced with a
dedicated bridge, preserving the volume. Bridge networking permits container egress;
this project does not promise an egress firewall. Network semantics are described in
[Docker's bridge documentation](https://docs.docker.com/engine/network/drivers/bridge/).

The host runs Python directly; no application container or Docker socket mount exists.
PostgreSQL has a 512 MiB memory limit and 128 MiB shared memory. The healthcheck uses
`pg_isready`: it proves server readiness, not application authentication. Integration
tests and the CLI separately prove restricted-role access and schema readiness.

`config.py` reads a private local file without shell evaluation. `database.py` constrains
the connection to the loopback address and verifies an authenticated database marker.
`transfers.py` owns transaction boundaries and the idempotency contract. `integrity.py`
uses one read-only repeatable snapshot. `cli.py` validates command arguments, formats JSON
and maps outcomes to exit codes. `safety.py` guards integration/restart operations.

Bootstrap uses `dbresilience_admin` (cluster superuser). A separate `dbresilience_owner`
is NOLOGIN and owns the schema objects. Normal commands use `dbresilience_app`.
Tests obtain administration only after container and database checks, and reset only
`dbresilience_test`. Both databases persist in the same volume; this is database-level
test isolation, not a separate PostgreSQL instance or protection against a hostile admin.

PostgreSQL supplies atomicity, row locks, constraints and commit durability under its
configured storage assumptions. Python supplies deterministic locking, request validation,
overflow prevention, matched ledger writes and duplicate-request reconciliation.
No custom WAL, storage engine or distributed transaction protocol is implemented.


## Phase 2 isolated experiment system

`compose.phase2.yaml` adds an independent PostgreSQL instance on loopback port 55434, with
its own credentials, marker, network and volume. Neither Phase 1 Compose file nor its SQL
or transaction implementation is changed. `Config.phase` defaults to 1; phase 2 reserves
exactly `dbresilience_phase2_crash`. Database authentication checks the phase as well as
project/token/name. The new empty cluster reuses the financial schema and then sets only
its metadata phase to 2. No migration runs against protected installations.

`wal.py` collects read-only PostgreSQL observations. `crash_safety.py` owns strict resource
validation, target enrollment and dry-run/opt-in fault injection. `experiments.py` orchestrates
bounded clients, IPC barriers, faults, recovery and reconciliation. `experiment_evidence.py`
records immutable per-run artifacts and checks an independent exact transfer/ledger model.
The existing `safety.py` dispatches Phase 2 lifecycle checks to the stricter target verifier.
Phase 1 defaults and algorithms remain unchanged.

The supervisor runs on the host; spawned clients use the restricted application role.
Only guarded administration/inspection connects as bootstrap administrator. No Docker socket
is mounted in any container. The experiment code is a local trusted operator tool, not an
API or remotely exposed fault service. See [WAL/crash recovery](wal-and-crash-recovery.md).


The corrective Phase 2 implementation adds `compose_validation.py` for strict pre-start
model validation and `private_paths.py` for descriptor-based private creation. `execution.py`
propagates monotonic budgets to subprocess, driver and framed IPC waits. `owned_clients.py`
manages only clients launched by the current supervisor; `experiment_client.py` receives
bounded synthetic work through an inherited socket. This replaces implicit process-exit joins.
`redaction.py` sanitizes public command argument metadata. PostgreSQL transactions and financial
SQL remain unchanged. Subsequent Gate B financial/client runs and the one-shot native
SQL/IPC/helper harness validated the recorded corrected runtime; see the
[closure](phase2-closure.md) and [audit remediation](phase2-audit-remediation.md).
The current corrected server-crash/recovery path and a fresh corrected bootstrap remain
NOT VERIFIED. Gated CR-LOAD demonstrates concurrent open transactions; sustained traffic
and COMMIT activity during failure remain NOT VERIFIED. Its behavior is unchanged.

## Phase 3 backup and PITR lab

```mermaid
flowchart LR
    P[primary :55437] -->|archive-push| A[(wal_archive)]
    P -->|backup| R[(repository)]
    R -->|restore, read-only mounts| V[(recovery_data)]
    A -->|archive-get| V
    V --> RS[recovery :55438, paused at target]
```

Project `dbresilience_pitr`, image `dbresilience-pitr:pg18.6-pgbackrest2.60.0`: the pinned
base plus pgBackRest 2.60.0. Storage is separate for the primary, the repository, the WAL
archive and the restore target.

The recovery service runs `postgres` directly, so an empty volume fails instead of running
initdb. `pitr.py` validates container and volume identity with `backup_safety.py`, and
plans restores with `recovery.prepare_restore`. The empty target, verified backup metadata,
archived WAL and free space are all preconditions. Details: [backup and PITR](backup-and-pitr.md).

## Phase 4 replication lab

```mermaid
flowchart LR
    PR[primary 172.30.4.2 :55439] -->|streaming, slot standby1, async| SB[standby 172.30.4.3 :55440]
    C[run_repl.py] -.->|promotion_guard: stopped + isolated + unreachable + drained| SB
```

Project `dbresilience_repl`, image `dbresilience-repl:pg18.6`, fixed subnet
`172.30.4.0/28`. `pg_hba` accepts replication only from the standby's address. The standby
initializes only by `pg_basebackup` on an empty volume. Promotion has one guarded path, and
the controller refuses to restart a failed-over primary. Details:
[replication and failover](replication-and-failover.md).

## Phase 5 quality

- **CI** (`.github/workflows/ci.yml`) runs Ruff, the safe unit suite, the results check and
  gitleaks over the Git history and the checked-out tree. It runs no Docker, PostgreSQL or
  destructive jobs.
- **Results.** `results.py` builds `results/` from committed evidence and validates it
  against `results/schema.json`.

