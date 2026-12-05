"""Harness preparation only: every SQL, IPC and child interaction below is simulated."""

import ast
import hashlib
import importlib.util
import json
import os
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import psycopg
import pytest

from dbresilience.config import Config, ConfigurationError
from dbresilience.execution import DeadlineExpired
from dbresilience.owned_clients import CleanupIncomplete

spec = importlib.util.spec_from_file_location(
    "runtime_harness_under_test",
    Path(__file__).resolve().parents[2] / "scripts/check_phase2_runtime.py",
)
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


def config(**changes):
    return Config(
        55434,
        "synthetic-app",
        "synthetic-admin",
        "synthetic-marker",
        project="dbresilience_phase2_crash",
        phase=2,
        database=changes.get("database", "dbresilience_test"),
    )


def args(**changes):
    return SimpleNamespace(
        **{
            "execute": True,
            "container_id": harness.CONTAINER,
            "cluster_id": harness.CLUSTER,
            "env_file": Path(".local/phase2/.env"),
            **changes,
        }
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"execute": False},
        {"execute": "yes"},
        {"execute": None},
        {"container_id": "unexpected"},
        {"cluster_id": "unexpected"},
    ],
)
def test_authorization_rejection_precedes_every_resource_access(monkeypatch, changes):
    load = Mock(side_effect=AssertionError("Configuration must not be loaded"))
    target = Mock(side_effect=AssertionError("Docker must not be contacted"))
    evidence = Mock(side_effect=AssertionError("No evidence may be created"))
    monkeypatch.setattr(harness.Config, "load", load)
    monkeypatch.setattr(harness, "verify_target", target)
    monkeypatch.setattr(harness, "private_directory", evidence)
    with pytest.raises(ConfigurationError):
        harness.run(args(**changes))
    load.assert_not_called()
    target.assert_not_called()
    evidence.assert_not_called()


@pytest.mark.parametrize("unsafe", [Config(55432, "a", "b", "c"), config(database="dbresilience")])
def test_unexpected_lab_or_application_database_is_rejected(monkeypatch, unsafe):
    monkeypatch.setattr(harness.Config, "load", lambda *a, **kw: unsafe)
    target = Mock()
    monkeypatch.setattr(harness, "verify_target", target)
    with pytest.raises(ConfigurationError):
        harness.checked_config(args())
    target.assert_not_called()


def test_enrolled_replacement_is_rejected(monkeypatch):
    load = Mock(return_value=config())
    monkeypatch.setattr(harness.Config, "load", load)
    monkeypatch.setattr(
        harness,
        "verify_target",
        lambda c: {
            "container_id": "replacement",
            "cluster_identifier": harness.CLUSTER,
        },
    )
    with pytest.raises(ConfigurationError):
        harness.checked_config(args())
    assert load.call_args.kwargs == {"test": True}


@pytest.fixture
def clock(monkeypatch):
    from dbresilience import execution

    state = SimpleNamespace(now=0.0)
    monkeypatch.setattr(execution, "time", SimpleNamespace(monotonic=lambda: state.now))
    monkeypatch.setattr(harness, "time", SimpleNamespace(monotonic=lambda: state.now))
    return state


@pytest.mark.parametrize("behavior", ["timeout", "early", "open", "success"])
def test_query_probe_requires_native_expiry_and_closed_connection(monkeypatch, clock, behavior):
    class Connection:
        closed = False
        info = SimpleNamespace(
            dbname="dbresilience_test",
            user="dbresilience_app",
            hostaddr="127.0.0.1",
            port=55434,
            backend_pid=42,
        )

        def execute(self, sql):
            if sql == "SELECT pg_sleep(2)":
                if behavior == "success":
                    return None
                if behavior != "early":
                    clock.now = 0.25
                self.closed = behavior != "open"
                raise psycopg.errors._WaitTimeout("Synthetic native wait timeout")
            assert sql in {
                "BEGIN READ ONLY",
                "SELECT current_setting('server_version_num')::int AS v",
            }
            return Mock(fetchone=lambda: {"v": 180006})

        close = Mock()

    conn = Connection()
    observer = Mock()
    observer.__enter__ = Mock(return_value=observer)
    observer.__exit__ = Mock(return_value=None)
    observer.execute.return_value.fetchone.return_value = {"gone": True}
    monkeypatch.setattr(harness, "DeadlineConnection", Connection)
    monkeypatch.setattr(harness, "connect", lambda c, admin=False: observer if admin else conn)
    observer.execute.return_value.fetchone.return_value = None

    @contextmanager
    def session(c, admin=False):
        try:
            yield (
                (observer if admin else conn),
                {"pid": 42, "backend_start": "synthetic-start", "database_oid": "1"},
            )
        finally:
            if not admin:
                conn.close()

    monkeypatch.setattr(harness, "checked_session", session, raising=False)
    if behavior == "timeout":
        result = harness.query_timeout(config())
        assert result["closed"] and result["backend_gone"]
        assert result["measurement"]["elapsed_seconds"] == 0.25
    else:
        with pytest.raises((AssertionError, ConfigurationError, RuntimeError)):
            harness.query_timeout(config())
    conn.close.assert_called_once()


@pytest.mark.parametrize("behavior", ["timeout", "early", "mismatch", "eof"])
def test_ipc_probe_does_not_confuse_other_failures_with_a_deadline(monkeypatch, clock, behavior):
    first, second = Mock(), Mock()
    second.poll.return_value = False
    counter = 0

    def receive():
        nonlocal counter
        counter += 1
        if counter == 1:
            return {} if behavior == "mismatch" else {"probe": "runtime-ipc", "sequence": 1}
        if behavior == "eof":
            raise EOFError("Synthetic peer closure")
        if behavior != "early":
            clock.now = 0.1
        raise DeadlineExpired("Synthetic empty receive timeout")

    second.recv.side_effect = receive
    monkeypatch.setattr(harness, "channel_pair", lambda: (first, second))
    if behavior == "timeout":
        assert harness.ipc_timeout()["empty_receive_timeout"]
    else:
        with pytest.raises((ConfigurationError, EOFError, RuntimeError)):
            harness.ipc_timeout()
    first.close.assert_called_once()
    second.close.assert_called_once()


@pytest.fixture
def fake_child(monkeypatch):
    parent, child = Mock(), Mock()
    child.socket.fileno.return_value = 42
    process = Mock(pid=123456, returncode=None)
    client = Mock(released=False)
    client.process = process
    client.pid = process.pid
    client.is_alive.return_value = False

    def clean():
        client.released = True
        process.returncode = -harness.signal.SIGKILL

    client.cleanup.side_effect = clean

    def launched(command, **kwargs):
        process.args = list(command)
        return process

    launcher = Mock(side_effect=launched)
    constructor = Mock(return_value=client)
    monkeypatch.setattr(harness, "channel_pair", lambda: (parent, child))
    monkeypatch.setattr(harness.subprocess, "Popen", launcher)
    monkeypatch.setattr(harness, "OwnedClient", constructor)
    monkeypatch.setattr(harness, "uuid4", lambda: SimpleNamespace(hex="synthetic-nonce"))
    parent.recv.return_value = {
        "pid": process.pid,
        "parent": os.getpid(),
        "nonce": "synthetic-nonce",
        "term_ignored": True,
        "watchdog_seconds": 11,
    }
    return SimpleNamespace(
        parent=parent, process=process, client=client, launcher=launcher, constructor=constructor
    )


def test_only_fresh_fixed_child_is_used_without_credentials(fake_child):
    result = harness.owned_cleanup()
    assert result["released"] and result["exit_code"] == -9
    command = fake_child.launcher.call_args.args[0]
    assert command == [
        harness.sys.executable,
        "-c",
        harness.CHILD_SOURCE,
        harness.CHILD_MARKER,
        "42",
        str(os.getpid()),
        "synthetic-nonce",
    ]
    options = fake_child.launcher.call_args.kwargs
    assert options["pass_fds"] == (42,) and options["close_fds"]
    assert set(options["env"]) == {"PATH", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"}
    assert fake_child.constructor.call_args.args[0] is fake_child.process
    assert fake_child.constructor.call_args.kwargs["token"] is harness._LAUNCH_TOKEN


def test_wrong_handshake_never_selects_a_different_signal_target(fake_child):
    fake_child.parent.recv.return_value["pid"] = -1
    with pytest.raises(ConfigurationError):
        harness.owned_cleanup()
    fake_child.client.cleanup.assert_called_once()
    assert fake_child.constructor.call_args.args[0] is fake_child.process


def test_cleanup_failure_preserves_primary_and_bounds_watchdog_reap(fake_child):
    original = CleanupIncomplete("Synthetic cleanup failure")
    fake_child.client.cleanup.side_effect = original
    with pytest.raises(CleanupIncomplete) as error:
        harness.owned_cleanup()
    assert error.value is original
    assert original.observation["measurement"]["operation_outcome"] == "cleanup_incomplete"
    fake_child.process.wait.assert_called_once_with(timeout=13)
    assert any("Owned cleanup failed" in note for note in error.value.__notes__)


def test_helper_has_finite_lifetime_and_no_database_or_external_signal_calls():
    tree = ast.parse(harness.CHILD_SOURCE)
    text = harness.CHILD_SOURCE
    assert "signal.alarm(12)" in text and "Event().wait(10)" in text
    assert "os.getppid()" in text and "signal.SIG_IGN" in text
    assert not any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr in {"kill", "killpg", "connect", "execute", "Popen", "run"}
        for n in ast.walk(tree)
    )


@pytest.fixture
def isolated_run(monkeypatch, tmp_path):
    for name in ("execution.py", "owned_clients.py", "database.py"):
        p = tmp_path / "src/dbresilience" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("synthetic")
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    monkeypatch.setattr(harness, "checked_config", lambda a: (config(), {"cluster": "synthetic"}))
    monkeypatch.setattr(harness, "verify_target", lambda c: {"cluster": "synthetic"})
    monkeypatch.setattr(
        harness, "checked_target", lambda c: {"cluster": "synthetic"}, raising=False
    )
    monkeypatch.setattr(
        harness, "snapshot", lambda c: {"accounts": [], "transfers": [], "ledger_entries": []}
    )
    monkeypatch.setattr(
        harness, "run_command", lambda *a, **kw: SimpleNamespace(stdout="baseline\n")
    )
    for name in ("query_timeout", "ipc_timeout", "owned_cleanup"):
        monkeypatch.setattr(harness, name, lambda *a, **kw: {"simulated": True})
    return tmp_path


def test_all_checks_and_preservation_precede_final_success(isolated_run):
    folder = isolated_run / harness.run(args())
    result = json.loads((folder / "result.json").read_text())
    assert result["status"] == "passed" and len(result["checks"]) == 3
    hashes = json.loads((folder / "sha256.json").read_text())
    assert all(
        hashlib.sha256((folder / n).read_bytes()).hexdigest() == h for n, h in hashes.items()
    )
    assert all(not p.stat().st_mode & 0o077 for p in folder.iterdir())


@pytest.mark.parametrize(
    "error,status",
    [
        (RuntimeError("synthetic"), "failed"),
        (DeadlineExpired("synthetic"), "inconclusive"),
        (CleanupIncomplete("synthetic"), "inconclusive"),
    ],
)
def test_failed_checks_never_publish_success(monkeypatch, isolated_run, error, status):
    monkeypatch.setattr(harness, "query_timeout", Mock(side_effect=error))
    with pytest.raises(type(error)) as caught:
        harness.run(args())
    assert caught.value is error
    folder = next((isolated_run / ".local/phase2-runtime-validation").iterdir())
    assert not (folder / "result.json").exists()
    assert json.loads((folder / "failure.json").read_text())["status"] == status


def test_hash_publication_failure_cannot_leave_passed_evidence(monkeypatch, isolated_run):
    original = harness.atomic_create

    def fail(path, data):
        if path.name == "sha256.json":
            raise OSError("Synthetic hash publication failure")
        original(path, data)

    monkeypatch.setattr(harness, "atomic_create", fail)
    with pytest.raises(OSError):
        harness.run(args())
    folder = next((isolated_run / ".local/phase2-runtime-validation").iterdir())
    assert not (folder / "result.json").exists()


def test_cli_missing_opt_in_never_contacts_resources(monkeypatch):
    load = Mock()
    monkeypatch.setattr(harness.Config, "load", load)
    with pytest.raises(ConfigurationError):
        harness.main(["--container-id", harness.CONTAINER, "--cluster-id", harness.CLUSTER])
    load.assert_not_called()


@pytest.fixture
def query_stage(monkeypatch, clock):
    """Shared old/new API fake, also usable for isolated red regression replay."""
    stage = SimpleNamespace(
        delay=0.25,
        error=psycopg.errors._WaitTimeout("synthetic"),
        closed_on_error=True,
        observer_row=None,
        statements=[],
    )

    class Connection:
        closed = False
        info = SimpleNamespace(
            dbname="dbresilience_test",
            user="dbresilience_app",
            hostaddr="127.0.0.1",
            port=55434,
            backend_pid=42,
        )

        def execute(self, sql, params=None):
            stage.statements.append((sql, params))
            if sql == "SELECT pg_sleep(2)":
                clock.now = stage.delay
                self.closed = stage.closed_on_error
                if stage.error is not None:
                    raise stage.error
                return Mock()
            return Mock(fetchone=lambda: {"v": 180006})

        def close(self):
            self.closed = True

    conn = Connection()
    observer = Mock()
    observer.__enter__ = Mock(return_value=observer)
    observer.__exit__ = Mock(return_value=None)

    def observe(sql, params=None):
        stage.statements.append((sql, params))
        return Mock(fetchone=lambda: {"gone": True} if "NOT EXISTS" in sql else stage.observer_row)

    observer.execute.side_effect = observe

    @contextmanager
    def session(c, admin=False):
        try:
            yield (
                (observer if admin else conn),
                {"pid": 42, "backend_start": "original-start", "database_oid": "1"},
            )
        finally:
            if not admin:
                conn.close()

    monkeypatch.setattr(harness, "DeadlineConnection", Connection)
    monkeypatch.setattr(harness, "connect", lambda c, admin=False: observer if admin else conn)
    monkeypatch.setattr(harness, "checked_session", session, raising=False)
    return stage


@pytest.mark.parametrize("delay", [0.276, 1.0])
def test_red_late_sql_timeout_rejected(query_stage, delay):
    query_stage.delay = delay
    with pytest.raises(RuntimeError):
        harness.query_timeout(config())


@pytest.mark.parametrize(
    "kind",
    [
        "reset",
        "server_disconnect",
        "generic",
        "server_cancel",
        "connect_timeout",
        "cancel_timeout",
        "forged_context",
    ],
)
def test_unrelated_driver_errors_never_prove_client_deadline(query_stage, kind):
    errors = {
        "reset": psycopg.OperationalError("Synthetic connection reset"),
        "server_disconnect": psycopg.OperationalError("Synthetic unexpected server disconnect"),
        "generic": psycopg.OperationalError("Synthetic generic OperationalError"),
        "server_cancel": psycopg.errors.QueryCanceled("Synthetic server statement_timeout"),
        "connect_timeout": psycopg.errors.ConnectionTimeout("Synthetic connect timeout"),
        "cancel_timeout": psycopg.errors.CancellationTimeout("Synthetic cancel timeout"),
        "forged_context": psycopg.OperationalError("Synthetic unrelated controller"),
    }
    errors["forged_context"].__context__ = DeadlineExpired("Synthetic unrelated scope")
    query_stage.error = errors[kind]
    with pytest.raises(RuntimeError) as caught:
        harness.query_timeout(config())
    assert caught.value.__cause__ is errors[kind]


def test_red_generic_operational_error_rejected(query_stage):
    query_stage.error = psycopg.OperationalError("Synthetic generic failure at deadline")
    with pytest.raises(RuntimeError):
        harness.query_timeout(config())


@pytest.mark.parametrize("delay", [0.10, 0.26, 1.0])
def test_query_success_is_never_relabelled_as_deadline_expiration(query_stage, delay):
    query_stage.delay = delay
    query_stage.error = None
    with pytest.raises(RuntimeError):
        harness.query_timeout(config())


def test_timing_records_explicit_budget_and_tolerance(query_stage):
    query_stage.delay = 0.275
    result = harness.query_timeout(config())
    value = result["measurement"]
    assert value == {
        "stage": "query",
        "started_monotonic": 0.0,
        "configured_deadline_monotonic": 0.25,
        "nominal_budget_seconds": 0.25,
        "tolerance_seconds": 0.025,
        "maximum_duration_seconds": 0.275,
        "completed_monotonic": 0.275,
        "elapsed_seconds": 0.275,
        "nominal_deadline_expired": True,
        "deadline_met": True,
        "completion": "inside_allowed_bound",
        "operation_outcome": "exception",
    }
    assert result["timeout_origin"] == "psycopg_3.3.6_wait_timeout"


def test_real_project_controller_exception_chain_is_attributable(query_stage, clock):
    from dbresilience import execution

    connection = object.__new__(execution.DeadlineConnection)
    connection.pgconn = SimpleNamespace(socket=42, finish=Mock(), status=psycopg.pq.ConnStatus.BAD)
    with execution.deadline_scope(0.25, check_exit=False):
        clock.now = 0.25
        try:
            connection.wait(iter(()))  # Deadline check fails before any socket operation.
        except psycopg.OperationalError as error:
            controller_error = error
    clock.now = 0.0
    query_stage.error = controller_error
    result = harness.query_timeout(config())
    assert result["timeout_origin"] == "project_deadline_controller"
    assert isinstance(controller_error.__context__, DeadlineExpired)


def test_backend_reuse_is_not_confused_with_the_original_session(query_stage):
    query_stage.observer_row = {"pid": 42, "backend_start": "reused-start", "database_oid": "1"}
    result = harness.query_timeout(config())
    assert result["backend"] == {"pid": 42, "backend_start": "original-start", "database_oid": "1"}
    assert result["cleanup_observations"][-1]["original_backend_present"] is False
    assert query_stage.statements[-1][1] == (42,)


@pytest.mark.parametrize("delay", [0.111, 0.5])
def test_red_late_ipc_timeout_rejected(monkeypatch, clock, delay):
    first, second = Mock(), Mock()
    second.poll.return_value = False
    calls = 0

    def receive():
        nonlocal calls
        calls += 1
        if calls == 1:
            return {"probe": "runtime-ipc", "sequence": 1}
        clock.now = delay
        raise DeadlineExpired("Synthetic late receive")

    second.recv.side_effect = receive
    monkeypatch.setattr(harness, "channel_pair", lambda: (first, second))
    with pytest.raises(RuntimeError):
        harness.ipc_timeout()


@pytest.mark.parametrize("delay", [5.051, 8.0])
def test_red_late_owned_cleanup_rejected(fake_child, clock, delay):
    def cleanup():
        clock.now = delay
        fake_child.client.released = True
        fake_child.process.returncode = -9

    fake_child.client.cleanup.side_effect = cleanup
    with pytest.raises(RuntimeError):
        harness.owned_cleanup()


def test_cleanup_budget_has_only_small_explicit_tolerance(fake_child, clock):
    def cleanup():
        clock.now = 5.05
        fake_child.client.released = True
        fake_child.process.returncode = -9

    fake_child.client.cleanup.side_effect = cleanup
    assert harness.owned_cleanup()["measurement"]["deadline_met"]


@pytest.fixture
def sql_sessions(monkeypatch, clock):
    state = SimpleNamespace(
        cluster=harness.CLUSTER,
        marker=True,
        endpoint=55434,
        database="dbresilience_test",
        denied=False,
        mismatch=False,
        target={"container_id": harness.CONTAINER, "cluster_identifier": harness.CLUSTER},
        workload=[],
        connections=[],
    )

    class Session:
        closed = False

        def __init__(self, admin):
            self.admin = admin
            self.info = SimpleNamespace(
                dbname=state.database,
                user="dbresilience_admin" if admin else "dbresilience_app",
                hostaddr="127.0.0.1",
                port=state.endpoint,
                backend_pid=84 if admin else 42,
            )

        def execute(self, sql, params=None):
            row = None
            if "FROM lab.lab_metadata m" in sql:
                row = (
                    None
                    if not state.marker
                    else {
                        "database": state.database,
                        "role": self.info.user,
                        "version": 180006,
                        "server_port": 5432,
                        "project": "dbresilience_phase2_crash",
                        "phase": 2,
                        "database_name": state.database,
                        "token_matches": True,
                        "pid": self.info.backend_pid,
                        "backend_start": "admin-start" if self.admin else "app-start",
                        "database_oid": "1",
                    }
                )
            elif "FROM pg_control_system()" in sql:
                if state.denied:
                    raise psycopg.errors.InsufficientPrivilege("Synthetic cluster identity denial")
                row = {"cluster_identifier": state.cluster}
            elif "NOT EXISTS" in sql:
                row = {"gone": True}
            elif "FROM pg_stat_activity WHERE pid=%s" in sql:
                row = {
                    "pid": 42,
                    "backend_start": "different" if state.mismatch else "app-start",
                    "database_oid": "1",
                    "database": state.database,
                    "role": "dbresilience_app",
                }
            elif "current_setting('server_version_num')::int AS v" in sql:
                row = {"v": 180006}
            elif sql == "SELECT pg_sleep(2)":
                state.workload.append(sql)
                clock.now = 0.25
                self.closed = True
                raise psycopg.errors._WaitTimeout("Synthetic native timeout")
            elif sql.startswith("SELECT * FROM lab."):
                state.workload.append(sql)
            return Mock(fetchone=lambda: row, fetchall=lambda: [])

        def close(self):
            self.closed = True

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

    def dial(c, admin=False):
        conn = Session(admin)
        state.connections.append(conn)
        return conn

    monkeypatch.setattr(harness, "connect", dial)
    monkeypatch.setattr(harness, "DeadlineConnection", Session)
    monkeypatch.setattr(harness, "verify_target", lambda c: state.target)
    return state


@pytest.mark.parametrize(
    "change", ["cluster", "database", "marker", "endpoint", "denied", "mismatch"]
)
def test_sql_identity_failure_prevents_all_workload(sql_sessions, change):
    values = {
        "cluster": "different-cluster",
        "database": "dbresilience",
        "marker": False,
        "endpoint": 55435,
        "denied": True,
        "mismatch": True,
    }
    setattr(sql_sessions, change, values[change])
    with pytest.raises((ConfigurationError, psycopg.errors.InsufficientPrivilege)):
        with harness.checked_session(config()) as (conn, _):
            conn.execute("SELECT pg_sleep(2)")
    assert not sql_sessions.workload
    assert all(c.closed for c in sql_sessions.connections)


def test_red_cluster_replacement_between_stages_rejected(monkeypatch, sql_sessions):
    monkeypatch.setattr(harness.Config, "load", lambda *a, **kw: config())
    harness.checked_config(args())  # Initial stage matches.
    sql_sessions.target = {"container_id": harness.CONTAINER, "cluster_identifier": "substituted"}
    with pytest.raises(ConfigurationError):
        harness.query_timeout(config())
    assert not sql_sessions.workload


def test_snapshot_uses_revalidated_session_and_witness(sql_sessions):
    result = harness.snapshot(config())
    assert result == {"accounts": [], "transfers": [], "ledger_entries": []}
    assert len(sql_sessions.connections) == 2
    assert len(sql_sessions.workload) == 3


def test_snapshot_cannot_read_a_substituted_cluster(sql_sessions):
    sql_sessions.cluster = "other"
    with pytest.raises(ConfigurationError):
        harness.snapshot(config())
    assert not sql_sessions.workload


def test_red_unrelated_process_object_rejected(fake_child):
    unrelated = Mock()
    fake_child.client.process = unrelated
    with pytest.raises(ConfigurationError):
        harness.owned_cleanup()
    fake_child.client.cleanup.assert_not_called()
    fake_child.process.wait.assert_called_once_with(timeout=13)
    unrelated.terminate.assert_not_called()
    unrelated.kill.assert_not_called()


@pytest.mark.parametrize("field,value", [("pid", -1), ("args", ["unrelated-command"])])
def test_changed_process_identity_prevents_cleanup(fake_child, field, value):
    if field == "pid":
        fake_child.client.pid = value
    else:
        fake_child.parent.recv.side_effect = lambda: (
            setattr(fake_child.process, "args", value)
            or {
                "pid": fake_child.process.pid,
                "parent": os.getpid(),
                "nonce": "synthetic-nonce",
                "term_ignored": True,
                "watchdog_seconds": 11,
            }
        )
    with pytest.raises(ConfigurationError):
        harness.owned_cleanup()
    fake_child.client.cleanup.assert_not_called()


@pytest.mark.parametrize(
    "violation", [None, "missing_credit", "wrong_balance", "duplicate", "negative"]
)
def test_snapshot_integrity_is_checked_without_new_sql(violation):
    value = {
        "accounts": [
            {"account_id": 1, "initial_balance_cents": 10, "balance_cents": 7},
            {"account_id": 2, "initial_balance_cents": 10, "balance_cents": 13},
        ],
        "transfers": [
            {
                "transfer_id": "synthetic-uuid",
                "from_account": 1,
                "to_account": 2,
                "amount_cents": 3,
                "state": "confirmed",
            }
        ],
        "ledger_entries": [
            {"transfer_id": "synthetic-uuid", "account_id": 1, "delta_cents": -3},
            {"transfer_id": "synthetic-uuid", "account_id": 2, "delta_cents": 3},
        ],
    }
    if violation == "missing_credit":
        value["ledger_entries"].pop()
    if violation == "wrong_balance":
        value["accounts"][0]["balance_cents"] = 6
    if violation == "duplicate":
        value["transfers"].append(value["transfers"][0])
    if violation == "negative":
        value["transfers"][0]["amount_cents"] = -3
    if violation:
        with pytest.raises(ConfigurationError):
            harness.integrity_summary(value)
    else:
        assert harness.integrity_summary(value) == {
            "ok": True,
            "accounts": 2,
            "transfers": 1,
            "ledger_entries": 2,
            "total_cents": 20,
        }


def test_installed_native_wait_timeout_contract_without_io():
    """A finite fake generator and ignored fd=-1 exercise no socket/database/process."""
    from psycopg import waiting
    from psycopg.waiting import WAIT_R

    def pending():
        yield WAIT_R
        yield WAIT_R

    with pytest.raises(psycopg.errors._WaitTimeout):
        waiting.wait(pending(), -1, interval=0.001, timeout=0.0)
