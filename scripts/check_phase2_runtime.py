"""Opt-in, read-only Phase 2 runtime checks; never a PostgreSQL fault injector."""

import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import traceback
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg

from dbresilience.config import Config
from dbresilience.crash_safety import check_config, require, verify_target
from dbresilience.database import connect
from dbresilience.execution import (
    Deadline,
    DeadlineConnection,
    DeadlineExpired,
    bounded,
    channel_pair,
    current_deadline,
    deadline_scope,
    run_command,
)
from dbresilience.experiment_evidence import atomic_create, json_text, snapshot_hash
from dbresilience.experiments import wait_until
from dbresilience.owned_clients import _LAUNCH_TOKEN, CleanupIncomplete, OwnedClient
from dbresilience.private_paths import private_directory
from dbresilience.redaction import sanitize_text
from dbresilience.safety import ROOT

CONTAINER = "f4f0527322c97dc60c3c4c5f1c0f4ae17f2ee084eefd33a73f5c348b55b29851"
CLUSTER = "7700426461194825772"
WAIT_CODE = DeadlineConnection.wait.__code__
LIMITS = {"query": (0.25, 0.025), "ipc": (0.10, 0.010), "cleanup": (5.0, 0.050)}
CHILD_MARKER = "dbresilience-runtime-helper"
CHILD_SOURCE = """
import os, signal, sys
signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
signal.alarm(12)
if sys.argv[1] != 'dbresilience-runtime-helper' or os.getppid() != int(sys.argv[3]):
    os._exit(125)
signal.signal(signal.SIGTERM, signal.SIG_IGN)
import socket
from threading import Event
from dbresilience.execution import Channel, deadline_scope
channel = Channel(socket.socket(fileno=int(sys.argv[2])))
with deadline_scope(2):
    channel.send({'pid': os.getpid(), 'parent': os.getppid(), 'nonce': sys.argv[4],
                  'term_ignored': True,
                  'watchdog_seconds': signal.getitimer(signal.ITIMER_REAL)[0]})
# Finite nonresponsive client: neither abort messages nor SIGTERM end this wait.
Event().wait(10)
os._exit(124)
"""


class ProbeInconclusive(RuntimeError):
    def __init__(self, reason, observation):
        super().__init__(reason)
        self.observation = {"reason": reason, **observation}


def measurement(stage):
    nominal, tolerance = LIMITS[stage]
    started = time.monotonic()
    return {
        "stage": stage,
        "started_monotonic": started,
        "configured_deadline_monotonic": started + nominal,
        "nominal_budget_seconds": nominal,
        "tolerance_seconds": tolerance,
        "maximum_duration_seconds": nominal + tolerance,
    }


def completed(value, outcome):
    ended = time.monotonic()
    elapsed = ended - value["started_monotonic"]
    met = 0 <= elapsed <= value["maximum_duration_seconds"]
    return {
        **value,
        "completed_monotonic": ended,
        "elapsed_seconds": elapsed,
        "nominal_deadline_expired": ended >= value["configured_deadline_monotonic"],
        "deadline_met": met,
        "completion": "invalid_clock"
        if elapsed < 0
        else ("inside_allowed_bound" if met else "late"),
        "operation_outcome": outcome,
    }


def enforce_bound(value, original=None):
    if not value["deadline_met"]:
        diagnostics = (
            {"type": type(original).__name__, "sqlstate": getattr(original, "sqlstate", None)}
            if original
            else {}
        )
        raise ProbeInconclusive(
            "operation_completed_" + value["completion"],
            {"measurement": value, "exception": diagnostics},
        ) from original


def timeout_origin(error):
    """Pinned 3.3.6 internal timer, or the project's traceable controller conversion only."""
    if error.sqlstate is not None:
        return None
    if isinstance(error, psycopg.errors._WaitTimeout):
        return "psycopg_3.3.6_wait_timeout"
    if isinstance(error.__context__, DeadlineExpired):
        trace = error.__traceback__
        while trace:
            if trace.tb_frame.f_code is WAIT_CODE:
                return "project_deadline_controller"
            trace = trace.tb_next
    return None


def checked_target(config):
    check_config(config)
    require(config.database == "dbresilience_test", "Only the isolated test database is allowed.")
    target = verify_target(config)
    require(
        target["container_id"] == CONTAINER and target["cluster_identifier"] == CLUSTER,
        "Enrolled target differs from the reviewed runtime target.",
    )
    return target


@contextmanager
def checked_session(config, *, admin=False):
    """Check Docker before dial; authenticate and bind every workload to its own session."""
    with deadline_scope(20):
        target = checked_target(config)
        conn = connect(config, admin=admin)
        try:
            role = "dbresilience_admin" if admin else "dbresilience_app"
            require(isinstance(conn, DeadlineConnection), "Native adapter not selected.")
            require(
                (conn.info.dbname, conn.info.user, conn.info.hostaddr, conn.info.port)
                == ("dbresilience_test", role, "127.0.0.1", 55434),
                "Unexpected authenticated endpoint, role or database.",
            )
            conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
            identity = conn.execute(
                "SELECT current_database() AS database,current_user AS role,"
                "current_setting('server_version_num')::int AS version,"
                "inet_server_port() AS server_port,m.project,m.phase,m.database_name,"
                "m.token=%s AS token_matches,a.pid,a.backend_start,a.datid::text AS database_oid "
                "FROM lab.lab_metadata m CROSS JOIN pg_stat_activity a "
                "WHERE m.singleton AND a.pid=pg_backend_pid()",
                (config.token,),
            ).fetchone()
            require(
                identity
                and identity["database"] == identity["database_name"] == config.database
                and identity["role"] == role
                and identity["project"] == config.project
                and identity["phase"] == 2
                and identity["token_matches"] is True
                and identity["version"] == 180006
                and identity["server_port"] == 5432
                and identity["pid"] == conn.info.backend_pid
                and identity["pid"] > 0
                and identity["backend_start"] is not None,
                "Session identity, backend or lab marker mismatch.",
            )
            if admin:
                cluster = conn.execute(
                    "SELECT system_identifier::text AS cluster_identifier FROM pg_control_system()"
                ).fetchone()
                require(
                    cluster and cluster["cluster_identifier"] == target["cluster_identifier"],
                    "Authenticated session cluster mismatch.",
                )
            else:
                # No extra privilege is granted to app: the verified admin witnesses this backend.
                with checked_session(config, admin=True) as (witness, _):
                    seen = witness.execute(
                        "SELECT pid,backend_start,datid::text AS database_oid,datname AS database,"
                        "usename AS role FROM pg_stat_activity WHERE pid=%s",
                        (identity["pid"],),
                    ).fetchone()
                    require(
                        seen
                        and all(
                            seen[k] == identity[k]
                            for k in ("pid", "backend_start", "database_oid", "database", "role")
                        ),
                        "Admin and application backend observations disagree.",
                    )
            yield conn, {**identity, "cluster_identifier": target["cluster_identifier"]}
        finally:
            conn.close()


def snapshot(config):
    with checked_session(config) as (conn, _):
        return {
            table: conn.execute(f"SELECT * FROM lab.{table} ORDER BY 1,2").fetchall()
            for table in ("accounts", "transfers", "ledger_entries")
        }


def integrity_summary(state):
    accounts = {a["account_id"]: a for a in state["accounts"]}
    require(len(accounts) == len(state["accounts"]), "Duplicate account in snapshot.")
    expected_legs = set()
    seen = set()
    for transfer in state["transfers"]:
        key = str(transfer["transfer_id"])
        source, destination, amount = (
            transfer[k] for k in ("from_account", "to_account", "amount_cents")
        )
        require(
            key not in seen
            and source in accounts
            and destination in accounts
            and source != destination
            and amount > 0
            and transfer["state"] == "confirmed",
            "Invalid or duplicated confirmed transfer.",
        )
        seen.add(key)
        expected_legs.update({(key, source, -amount), (key, destination, amount)})
    actual = {
        (str(e["transfer_id"]), e["account_id"], e["delta_cents"]) for e in state["ledger_entries"]
    }
    require(
        actual == expected_legs and len(actual) == len(state["ledger_entries"]),
        "Incomplete, duplicated or incorrect ledger legs.",
    )
    for key, account in accounts.items():
        balance = account["initial_balance_cents"] + sum(e[2] for e in actual if e[1] == key)
        require(
            balance == account["balance_cents"] and balance >= 0,
            "Account reconciliation or nonnegative balance failed.",
        )
    return {
        "ok": True,
        "accounts": len(accounts),
        "transfers": len(seen),
        "ledger_entries": len(actual),
        "total_cents": sum(a["balance_cents"] for a in accounts.values()),
    }


def checked_config(args):
    # Authorization is checked before configuration, Docker, SQL or evidence creation.
    require(args.execute is True, "Runtime checks require separately reviewed --execute opt-in.")
    require(
        args.container_id == CONTAINER and args.cluster_id == CLUSTER,
        "Only the previously verified Phase 2 target is permitted.",
    )
    config = Config.load(args.env_file, test=True)
    require(psycopg.__version__ == "3.3.6", "Timeout attribution requires reviewed psycopg 3.3.6.")
    return config, checked_target(config)


def query_timeout(config):
    """A slow SELECT must expire in the native driver and close its own connection."""
    check_config(config)
    require(config.database == "dbresilience_test", "Query probe requires the test database.")
    with deadline_scope(30):
        with checked_session(config) as (conn, identity):
            timing = measurement("query")
            error = None
            try:
                with deadline_scope(
                    deadline=Deadline(expires=timing["configured_deadline_monotonic"]),
                    check_exit=False,
                ) as budget:
                    require(
                        budget.expires == timing["configured_deadline_monotonic"],
                        "Insufficient parent budget for the intended query measurement.",
                    )
                    conn.execute("SELECT pg_sleep(2)")
            except psycopg.OperationalError as caught:
                error = caught
            observed = completed(timing, "exception" if error else "query_returned")
            enforce_bound(observed, error)
            origin = timeout_origin(error) if error is not None else None
            diagnostics = (
                {"type": type(error).__name__, "sqlstate": error.sqlstate} if error else {}
            )
            if not (origin and conn.closed and observed["nominal_deadline_expired"]):
                raise ProbeInconclusive(
                    "unproven_client_deadline",
                    {
                        "measurement": observed,
                        "exception": diagnostics,
                        "closed": conn.closed,
                        "timeout_origin": origin,
                    },
                ) from error
        observed_backend = {
            "pid": identity["pid"],
            "backend_start": identity["backend_start"],
            "database_oid": identity["database_oid"],
        }
        cleanup_observations = []

        def gone():
            with checked_session(config, admin=True) as (observer, observer_identity):
                row = observer.execute(
                    "SELECT pid,backend_start,datid::text AS database_oid "
                    "FROM pg_stat_activity WHERE pid=%s",
                    (identity["pid"],),
                ).fetchone()
                same = row is not None and all(
                    row[k] == observed_backend[k] for k in observed_backend
                )
                cleanup_observations.append(
                    {
                        "observed": row,
                        "original_backend_present": same,
                        "observer_identity": observer_identity,
                    }
                )
                return not same

        wait_until(gone, timeout=5)
        return {
            "measurement": observed,
            "closed": True,
            "backend_gone": True,
            "backend": observed_backend,
            "identity": identity,
            "exception": diagnostics,
            "timeout_origin": origin,
            "cleanup_observations": cleanup_observations,
        }


def ipc_timeout():
    with deadline_scope(2):
        first, second = channel_pair()
        try:
            value = {"probe": "runtime-ipc", "sequence": 1}
            first.send(value)
            require(second.recv() == value, "Real IPC frame mismatch.")
            require(not second.poll(), "Unexpected pending frame before empty receive.")
            timing = measurement("ipc")
            error = None
            try:
                with deadline_scope(
                    deadline=Deadline(expires=timing["configured_deadline_monotonic"]),
                    check_exit=False,
                ) as budget:
                    require(
                        budget.expires == timing["configured_deadline_monotonic"],
                        "Insufficient parent budget for intended IPC measurement.",
                    )
                    second.recv()  # Peer remains open, but deliberately sends no second frame.
            except DeadlineExpired as caught:
                error = caught
            observed = completed(timing, "deadline_expired" if error else "receive_returned")
            enforce_bound(observed, error)
            if not error or not observed["nominal_deadline_expired"]:
                raise ProbeInconclusive(
                    "unproven_ipc_deadline", {"measurement": observed}
                ) from error
            return {
                "round_trip": True,
                "empty_receive_timeout": True,
                "measurement": observed,
            }
        finally:
            first.close()
            second.close()


def require_owned(client, process, command):
    require(
        client.process is process and client.pid == process.pid and tuple(process.args) == command,
        "Owned process reference or command changed.",
    )
    client.validate()


@bounded(15)
def owned_cleanup(*, stderr=None):
    """Only a freshly created fixed Python helper can become the cleanup target."""
    parent, child = channel_pair()
    client = None
    process = None
    primary = None
    try:
        nonce = uuid4().hex
        command = [
            sys.executable,
            "-c",
            CHILD_SOURCE,
            CHILD_MARKER,
            str(child.socket.fileno()),
            str(os.getpid()),
            nonce,
        ]
        expected_command = tuple(command)
        current_deadline().check()
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            pass_fds=(child.socket.fileno(),),
            close_fds=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL if stderr is None else stderr,
            env={
                "PATH": os.defpath,
                "PYTHONPATH": str(ROOT / "src"),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
        )
        # Test-only construction token, as in existing unit tests: no external PID is accepted.
        client = OwnedClient(process, parent, token=_LAUNCH_TOKEN)
        require_owned(client, process, expected_command)
        current_deadline().check()
        child.close()
        with deadline_scope(3):
            ready = parent.recv()
            require(
                ready["pid"] == process.pid
                and ready["parent"] == os.getpid()
                and ready["nonce"] == nonce
                and ready["term_ignored"] is True
                and 0 < ready["watchdog_seconds"] <= 12,
                "Owned helper handshake or finite watchdog mismatch.",
            )
        timing = measurement("cleanup")
        require_owned(client, process, expected_command)
        try:
            client.cleanup()  # Existing cooperative / TERM / KILL path; no new signal path.
        except BaseException as error:
            error.observation = {"measurement": completed(timing, "cleanup_incomplete")}
            error.add_note(json.dumps(error.observation))
            raise
        observed = completed(timing, "cleaned_and_reaped")
        enforce_bound(observed)
        require(
            client.released and not client.is_alive() and process.returncode == -signal.SIGKILL,
            "Unresponsive owned helper was not killed and reaped by bounded cleanup.",
        )
        return {
            "pid": process.pid,
            "exit_code": process.returncode,
            "released": True,
            "measurement": observed,
            "cleanup_budget_seconds": 5,
        }
    except BaseException as error:
        primary = error
        raise
    finally:
        if client is not None and not client.released:
            try:
                require_owned(client, process, expected_command)
                client.cleanup()
            except Exception as cleanup_error:
                # Do not signal again or wait indefinitely: the fixed child self-exits by 12s.
                try:
                    process.wait(timeout=13)  # Original Popen only, never a substituted reference.
                except Exception as wait_error:
                    cleanup_error.add_note(f"Watchdog reap failed: {type(wait_error).__name__}")
                if primary is not None:
                    primary.add_note(f"Owned cleanup failed: {type(cleanup_error).__name__}")
                else:
                    raise
        elif process is not None and client is None:
            try:
                process.wait(timeout=13)
            except Exception as wait_error:
                if primary is None:
                    raise
                primary.add_note(f"Unconstructed helper reap failed: {type(wait_error).__name__}")
        parent.close()
        child.close()


def run(args):
    with deadline_scope(120, check_exit=False):
        config, target = checked_config(args)
        run_id = "runtime-probes-" + uuid4().hex
        with private_directory(ROOT, ".local", "phase2-runtime-validation", run_id) as private:
            previous_mask = os.umask(0o077)
            try:
                before = snapshot(config)
                before_integrity = integrity_summary(before)
                atomic_create(private.path / "before.json", json_text(before).encode())
                commit = run_command(
                    ["git", "rev-parse", "HEAD"],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=5,
                ).stdout.strip()
                value = {
                    "run_id": run_id,
                    "database": config.database,
                    "target": target,
                    "git_commit": commit,
                    "status": "inconclusive",
                    "checks": {},
                    "before_integrity": before_integrity,
                    "started_at_utc": datetime.now(UTC).isoformat(),
                    "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    "runtime_source_sha256": {
                        name: hashlib.sha256(
                            (ROOT / "src/dbresilience" / name).read_bytes()
                        ).hexdigest()
                        for name in ("execution.py", "owned_clients.py", "database.py")
                    },
                }
                atomic_create(private.path / "initial.json", json_text(value).encode())
                try:
                    value["checks"]["query_timeout"] = query_timeout(config)
                    value["checks"]["ipc_timeout"] = ipc_timeout()
                    with private.create_file("helper.stderr.txt") as helper_stderr:
                        value["checks"]["owned_cleanup"] = owned_cleanup(stderr=helper_stderr)
                    after = snapshot(config)
                    after_integrity = integrity_summary(after)
                    require(after == before, "Read-only probes changed the financial snapshot.")
                    require(
                        checked_target(config) == target, "Target identity changed during probes."
                    )
                    current_deadline().check()
                    atomic_create(private.path / "after.json", json_text(after).encode())
                    value.update(
                        status="passed",
                        snapshot_sha256=snapshot_hash(after),
                        finished_at_utc=datetime.now(UTC).isoformat(),
                        after_integrity=after_integrity,
                    )
                    result = json_text(value).encode()
                    hashes = {
                        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in private.path.iterdir()
                    }
                    hashes["result.json"] = hashlib.sha256(result).hexdigest()
                    atomic_create(private.path / "sha256.json", json_text(hashes).encode())
                    require(
                        all(
                            hashlib.sha256((private.path / n).read_bytes()).hexdigest() == h
                            for n, h in hashes.items()
                            if n != "result.json"
                        ),
                        "Prepared evidence hash mismatch.",
                    )
                    atomic_create(private.path / "result.json", result)
                except BaseException as error:
                    # Preserve the primary error and any published artifact; never retry in place.
                    try:
                        if not (private.path / "result.json").exists():
                            atomic_create(
                                private.path / "failure.json",
                                json_text(
                                    {
                                        "status": "inconclusive"
                                        if isinstance(
                                            error,
                                            (DeadlineExpired, CleanupIncomplete, ProbeInconclusive),
                                        )
                                        else "failed",
                                        "error_type": type(error).__name__,
                                        "checks": value["checks"],
                                        "observation": getattr(error, "observation", None),
                                        "diagnostics_sanitized": True,
                                        "diagnostics": sanitize_text(
                                            traceback.format_exc(),
                                            [
                                                v
                                                for secret in (
                                                    config.app_password,
                                                    config.admin_password,
                                                    config.token,
                                                )
                                                for v in (secret, secret[:16])
                                            ],
                                            root=ROOT,
                                            home=Path.home(),
                                        ),
                                    }
                                ).encode(),
                            )
                    except Exception as publication_error:
                        error.add_note(
                            f"Failure evidence unavailable: {type(publication_error).__name__}"
                        )
                    raise
                return str(private.path.relative_to(ROOT))
            finally:
                os.umask(previous_mask)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--env-file", type=Path, default=Path(".local/phase2/.env"))
    parser.add_argument("--container-id", required=True)
    parser.add_argument("--cluster-id", required=True)
    folder = run(parser.parse_args(argv))
    print(json.dumps({"status": "passed", "private_evidence": folder}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Driver diagnostics and exception arguments can contain private connection data.
        status = (
            "inconclusive"
            if isinstance(error, (DeadlineExpired, CleanupIncomplete, ProbeInconclusive))
            else "failed"
        )
        print(json.dumps({"status": status, "error_type": type(error).__name__}))
        raise SystemExit(1) from None
