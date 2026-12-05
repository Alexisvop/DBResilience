import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import psycopg
import pytest

from dbresilience import crash_safety, database, execution, experiments, owned_clients
from dbresilience.config import Config
from dbresilience.execution import Deadline, DeadlineExpired, deadline_scope


@pytest.fixture
def clock(monkeypatch):
    clock = SimpleNamespace(now=0.0)
    monkeypatch.setattr(execution, "time", SimpleNamespace(monotonic=lambda: clock.now))
    return clock


def test_predicate_success_after_deadline_is_rejected(clock):
    def late():
        clock.now = 120
        return True

    with pytest.raises(DeadlineExpired):
        experiments.wait_until(late, timeout=90)


def test_nested_operation_cannot_extend_parent_deadline(clock):
    with deadline_scope(2) as parent, deadline_scope(30) as child:
        assert child is parent
        assert child.remaining() == 2


def command_process():
    process = Mock(returncode=0, stdin=None, stdout=None, stderr=None)
    process.communicate.return_value = ("ok", "")
    process.poll.return_value = 0
    return process


def test_subprocess_receives_only_remaining_budget(clock, monkeypatch):
    process = command_process()
    monkeypatch.setattr(execution.subprocess, "Popen", Mock(return_value=process))
    with deadline_scope(10):
        clock.now = 7
        execution.run_command(["synthetic"], timeout=120)
    assert process.communicate.call_args.kwargs["timeout"] == 3


def test_docker_timeout_is_explicit_and_not_retried(clock, monkeypatch):
    process = command_process()
    process.communicate.side_effect = subprocess.TimeoutExpired(["docker"], 2)
    runner = Mock(return_value=process)
    monkeypatch.setattr(execution.subprocess, "Popen", runner)
    with pytest.raises(DeadlineExpired), deadline_scope(2):
        crash_safety.docker("inspect", "synthetic")
    assert runner.call_count == 1


def test_expired_operation_never_starts_another_subprocess(clock, monkeypatch):
    runner = Mock()
    monkeypatch.setattr(execution.subprocess, "Popen", runner)
    budget = Deadline(1)
    clock.now = 2
    with pytest.raises(DeadlineExpired), deadline_scope(deadline=budget):
        execution.run_command(["synthetic"])
    runner.assert_not_called()


def test_ipc_send_cannot_block_past_the_deadline(clock, monkeypatch):
    sock = Mock()
    channel = execution.Channel(sock)
    selector = Mock()
    selector.__enter__ = Mock(return_value=selector)
    selector.__exit__ = Mock(return_value=None)

    def select(timeout):
        clock.now += timeout
        return []

    selector.select.side_effect = select
    monkeypatch.setattr(execution.selectors, "DefaultSelector", lambda: selector)
    with pytest.raises(DeadlineExpired), deadline_scope(2):
        channel.send("synthetic")
    sock.send.assert_not_called()
    assert selector.select.call_args.args[0] == 2


def test_partial_ipc_receive_uses_one_deadline(clock, monkeypatch):
    sock = Mock()
    sock.recv.side_effect = [b"\x00\x00\x00\x05", b"ab"]
    channel = execution.Channel(sock)
    ready = Mock(side_effect=[True, True, DeadlineExpired("Synthetic incomplete frame")])
    monkeypatch.setattr(channel, "_ready", ready)
    with deadline_scope(1), pytest.raises(DeadlineExpired):
        channel.recv()
    budgets = [call.args[1] for call in ready.call_args_list]
    assert budgets[0] is budgets[1] is budgets[2]


def test_database_wait_timeout_closes_connection_and_preserves_driver_error(clock, monkeypatch):
    connection = object.__new__(execution.DeadlineConnection)
    connection.pgconn = SimpleNamespace(socket=42, finish=Mock(), status=psycopg.pq.ConnStatus.BAD)
    waiter = Mock(side_effect=psycopg.OperationalError("Synthetic native wait timeout"))
    monkeypatch.setattr(execution.waiting, "wait", waiter)
    with pytest.raises(psycopg.OperationalError), deadline_scope(2):
        connection.wait(iter(()))
    connection.pgconn.finish.assert_called_once()
    assert waiter.call_args.kwargs["timeout"] == 2


def test_late_database_ack_is_never_returned_as_success(clock, monkeypatch):
    connection = object.__new__(execution.DeadlineConnection)
    connection.pgconn = SimpleNamespace(socket=42, finish=Mock(), status=psycopg.pq.ConnStatus.BAD)

    def late(*args, **kwargs):
        clock.now = 3
        return "driver acknowledgement"

    monkeypatch.setattr(execution.waiting, "wait", late)
    with pytest.raises(psycopg.OperationalError), deadline_scope(2):
        connection.wait(iter(()))
    connection.pgconn.finish.assert_called_once()


def test_connection_handshake_uses_remaining_time_and_closes_late_connection(clock, monkeypatch):
    pgconn = SimpleNamespace(finish=Mock())
    monkeypatch.setattr(execution.generators, "connect", lambda s: (x for x in ()))

    def late(gen, **kwargs):
        assert kwargs["timeout"] == 2
        clock.now = 3
        return pgconn

    monkeypatch.setattr(execution.waiting, "wait_conn", late)
    with pytest.raises(DeadlineExpired), deadline_scope(2):
        execution.deadline_connect(autocommit=True, row_factory=None, hostaddr="127.0.0.1")
    pgconn.finish.assert_called_once()


def test_phase1_connection_does_not_use_phase2_deadline_connector(monkeypatch):
    config = Config(55432, "a", "b", "marker")
    connection = Mock()
    connection.execute.return_value.fetchone.return_value = dict(
        project=config.project,
        phase=1,
        token=config.token,
        database_name=config.database,
        actual=config.database,
    )
    original = Mock(return_value=connection)
    bounded = Mock(side_effect=AssertionError("Phase 1 connector changed"))
    monkeypatch.setattr(database.psycopg, "connect", original)
    monkeypatch.setattr(execution, "deadline_connect", bounded)
    with deadline_scope(1):
        assert database.connect(config) is connection
    assert original.call_args.kwargs["connect_timeout"] == 5
    assert "statement_timeout=15000" in original.call_args.kwargs["options"]
    bounded.assert_not_called()


class FakeProcess:
    def __init__(self, clock, *, unkillable=False):
        self.args = ["synthetic-owned-client"]
        self.pid = 123456
        self.code = None
        self.clock = clock
        self.unkillable = unkillable
        self.signals = []
        self.waits = []

    def poll(self):
        return self.code

    def wait(self, timeout):
        self.waits.append(timeout)
        if self.code is None:
            self.clock.now += timeout
            raise subprocess.TimeoutExpired(self.args, timeout)
        return self.code

    def terminate(self):
        self.signals.append("terminate")

    def kill(self):
        self.signals.append("kill")
        if not self.unkillable:
            self.code = -9


def owned(clock, **kwargs):
    process = FakeProcess(clock, **kwargs)
    channel = Mock()
    return owned_clients.OwnedClient(process, channel, token=owned_clients._LAUNCH_TOKEN)


def test_owned_unresponsive_client_has_bounded_escalation_and_idempotent_cleanup(clock):
    client = owned(clock)
    client.cleanup()
    assert client.released
    assert client.process.signals == ["terminate", "kill"]
    assert sum(client.process.waits) <= 5
    calls = list(client.process.waits)
    client.cleanup()
    assert client.process.waits == calls


def test_unkillable_owned_client_is_reported_and_never_waited_again(clock):
    client = owned(clock, unkillable=True)
    with pytest.raises(owned_clients.CleanupIncomplete) as first:
        client.cleanup()
    calls = list(client.process.waits)
    assert sum(calls) <= 5 and not client.released
    with pytest.raises(owned_clients.CleanupIncomplete) as second:
        client.cleanup()
    assert first.value is second.value
    assert client.process.waits == calls


@pytest.mark.parametrize("field,value", [("creator", -1), ("pid", -1), ("token", None)])
def test_changed_child_ownership_prevents_all_signals(clock, field, value):
    client = owned(clock)
    setattr(client, field, value)
    with pytest.raises(owned_clients.CleanupIncomplete):
        client.cleanup()
    assert not client.process.signals and not client.process.waits
    client.channel.send.assert_not_called()


def test_cleanup_uses_its_own_budget_after_operation_timeout(clock):
    client = owned(clock)
    deadline = Deadline(1)
    clock.now = 2
    # Set an expired outer budget without entering another operation.
    token = execution._ACTIVE.set(deadline)
    try:
        client.cleanup()
    finally:
        execution._ACTIVE.reset(token)
    assert client.released and client.process.code == -9


def test_channel_framing_round_trip_over_synthetic_in_memory_sockets(monkeypatch):
    class MemorySocket:
        def __init__(self):
            self.buffer = bytearray()

        def setblocking(self, value):
            pass

        def send(self, data):
            self.peer.buffer.extend(data)
            return len(data)

        def recv(self, size):
            result = bytes(self.buffer[:size])
            del self.buffer[:size]
            return result

        def close(self):
            pass

    a, b = MemorySocket(), MemorySocket()
    a.peer, b.peer = b, a
    first, second = execution.Channel(a), execution.Channel(b)
    monkeypatch.setattr(execution.Channel, "_ready", lambda self, *args, **kw: True)
    try:
        with deadline_scope(2):
            message = {"transfer_id": "synthetic-uuid", "amount_cents": 123}
            first.send(message)
            assert second.recv() == message
    finally:
        first.close()
        second.close()


def test_client_deadline_notification_cannot_be_reported_as_success(monkeypatch):
    pipe = Mock()
    pipe.recv.return_value = {"event": "unknown", "deadline_expired": True}
    with pytest.raises(DeadlineExpired):
        experiments.receive(pipe, Mock())


def test_subprocess_returning_success_after_deadline_is_rejected(clock, monkeypatch):
    process = command_process()

    def late(*args, **kwargs):
        clock.now = 3
        return ("ok", "")

    process.communicate.side_effect = late
    monkeypatch.setattr(execution.subprocess, "Popen", Mock(return_value=process))
    with pytest.raises(DeadlineExpired), deadline_scope(2):
        execution.run_command(["synthetic"])


def test_cleanup_failure_prevents_a_passed_scenario_result(monkeypatch, tmp_path):
    from dbresilience.owned_clients import CleanupIncomplete

    key = "11111111-2222-4333-8444-555555555555"
    record = Mock(value={"run_id": key, "commit_outcomes": [], "known_limitations": []})
    monkeypatch.setattr(experiments, "Record", lambda *a: record)
    monkeypatch.setattr(experiments, "verify_target", lambda c: {"image": "postgres@digest"})
    monkeypatch.setattr(experiments, "snapshot", lambda c: {})
    wal = [
        {
            "server": {"postgres_version": "synthetic"},
            "settings": [],
            "positions": {"insert_lsn": "0/1"},
        },
        {"positions": {"insert_lsn": "0/2"}},
    ]
    monkeypatch.setattr(experiments, "inspect_wal", Mock(side_effect=wal))
    children = [Mock(exitcode=0), Mock(exitcode=73)]
    children[0].cleanup.side_effect = CleanupIncomplete("Synthetic cleanup failure")
    monkeypatch.setattr(experiments, "launch", Mock(side_effect=[(c, Mock()) for c in children]))
    monkeypatch.setattr(
        experiments,
        "wait_ready",
        lambda *a: ({"commit_sent": False, "uncommitted_ledger_entries": 2, "backend_pid": 1}, []),
    )
    monkeypatch.setattr(experiments, "assert_open", lambda *a: None)
    monkeypatch.setattr(experiments, "assert_client_gone", lambda *a: None)
    monkeypatch.setattr(experiments, "finish_child", lambda *a: [{"event": "unknown"}])
    monkeypatch.setattr(experiments, "check_extension", lambda *a: None)
    monkeypatch.setattr(experiments, "verify", lambda c: {"ok": True})
    with pytest.raises(CleanupIncomplete):
        experiments.run_scenario(None, "CR-01", tmp_path)
    record.finish.assert_called_once_with("inconclusive")
    assert all(c.cleanup.call_count == 1 for c in children)
    assert record.value["cleanup_errors"] == ["CleanupIncomplete"]


def test_expired_database_operation_is_inconclusive_without_masking_driver_error(
    clock, monkeypatch, tmp_path
):
    original = psycopg.OperationalError("Synthetic driver failure at its deadline")
    record = Mock(value={})
    monkeypatch.setattr(experiments, "verify_target", lambda c: {})
    monkeypatch.setattr(experiments, "Record", lambda *a: record)

    def timeout(config):
        clock.now = 181
        raise original

    monkeypatch.setattr(experiments, "snapshot", timeout)
    with pytest.raises(psycopg.OperationalError) as error:
        experiments.run_scenario(None, "WAL-01", tmp_path)
    assert error.value is original
    record.finish.assert_called_once_with("inconclusive")


def test_command_timeout_never_drains_inherited_pipes_without_a_deadline(clock, monkeypatch):
    process = command_process()
    process.poll.return_value = None
    process.communicate.side_effect = subprocess.TimeoutExpired(["synthetic"], 1)
    monkeypatch.setattr(execution.subprocess, "Popen", Mock(return_value=process))
    with pytest.raises(DeadlineExpired), deadline_scope(1):
        execution.run_command(["synthetic"], capture_output=True)
    process.kill.assert_called_once()
    assert process.communicate.call_count == 1
    assert process.wait.call_args.kwargs["timeout"] == 2


def test_command_timeout_reports_unreaped_owned_process_without_retry(clock, monkeypatch):
    process = command_process()
    process.poll.return_value = None
    process.communicate.side_effect = subprocess.TimeoutExpired(["synthetic"], 1)
    process.wait.side_effect = subprocess.TimeoutExpired(["synthetic"], 2)
    monkeypatch.setattr(execution.subprocess, "Popen", Mock(return_value=process))
    with pytest.raises(DeadlineExpired) as error:
        execution.run_command(["synthetic"])
    assert any("cleanup incomplete" in note for note in error.value.__notes__)
    assert process.wait.call_count == 1


def test_evidence_git_metadata_uses_the_active_subprocess_budget(clock, monkeypatch, tmp_path):
    from dbresilience import experiment_evidence as evidence

    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    (tmp_path / "compose.phase2.yaml").write_text("synthetic")
    process = command_process()
    launcher = Mock(return_value=process)
    monkeypatch.setattr(execution.subprocess, "Popen", launcher)
    with deadline_scope(2):
        record = evidence.Record("WAL-01", tmp_path)
    assert record.value["git_commit_sha"] == "ok"
    assert launcher.call_count == 2
    assert all(call.kwargs["timeout"] == 2 for call in process.communicate.call_args_list)


def test_pipe_cleanup_failure_preserves_original_timeout(clock, monkeypatch):
    process = command_process()
    process.stdout = Mock()
    process.stdout.close.side_effect = OSError("Synthetic pipe cleanup failure")
    process.communicate.side_effect = subprocess.TimeoutExpired(["synthetic"], 1)
    monkeypatch.setattr(execution.subprocess, "Popen", Mock(return_value=process))
    with pytest.raises(DeadlineExpired) as error:
        execution.run_command(["synthetic"])
    assert any("pipe cleanup failed" in note for note in error.value.__notes__)
