"""PITR controller guards and evaluations with synthetic observations; no Docker or SQL."""

import argparse
import json

import pytest

from dbresilience import backup_safety as safety
from dbresilience import pitr

LABEL = safety.labels


def inspect_container(service="primary", *, state="running", mounts=None, ports=None):
    port = safety.PORTS[service]
    data = "primary_data" if service == "primary" else "recovery_data"
    ro = service == "recovery"
    return {
        "Name": f"/{safety.PROJECT}-{service}-1",
        "Id": "b" * 64,
        "Config": {
            "Image": safety.IMAGE,
            "Labels": LABEL(service) | {"com.docker.compose.service": service},
        },
        "HostConfig": {
            "Privileged": False,
            "PortBindings": ports or {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(port)}]},
        },
        "NetworkSettings": {"Networks": {f"{safety.PROJECT}_lab": {}}, "Ports": {}},
        "State": {"Status": state},
        "Mounts": mounts
        or [
            {"Type": "volume", "Name": f"{safety.PROJECT}_repository",
             "Destination": safety.REPOSITORY, "RW": not ro},
            {"Type": "volume", "Name": f"{safety.PROJECT}_{data}",
             "Destination": "/var/lib/postgresql", "RW": True},
            {"Type": "volume", "Name": f"{safety.PROJECT}_wal_archive",
             "Destination": safety.REPOSITORY + "/archive", "RW": not ro},
        ],
    }  # fmt: skip


def inspect_volume(logical, *, project=safety.PROJECT):
    role = safety.VOLUMES.get(logical, "primary")
    labels = LABEL(role) | {"com.docker.compose.volume": logical}
    labels["com.docker.compose.project"] = project
    return {"Name": f"{safety.PROJECT}_{logical}", "Labels": labels, "Driver": "local"}


def test_stopped_container_is_validated_from_configured_bindings():
    observed = pitr.container_observation(inspect_container(state="exited"))
    safety.validate_container(observed, "primary", state="exited")
    running = pitr.container_observation(inspect_container("recovery"))
    with pytest.raises(safety.BackupSafetyError, match="unexpected_container_state"):
        safety.validate_container(running, "recovery")


@pytest.mark.parametrize(
    "change,code",
    [
        ({"ports": {"5432/tcp": [{"HostIp": "0.0.0.0", "HostPort": "55437"}]}}, "unsafe_ports"),
        (
            {"mounts": [{"Type": "bind", "Name": None, "Source": "/var/run/docker.sock",
                         "Destination": "/var/run/docker.sock", "RW": True}]},
            "unapproved_mounts",
        ),
    ],
)  # fmt: skip
def test_unsafe_observations_are_refused(change, code):
    observed = pitr.container_observation(inspect_container(**change))
    with pytest.raises(safety.BackupSafetyError, match=code):
        safety.validate_container(observed, "primary")


def test_multiple_networks_are_refused():
    raw = inspect_container()
    raw["NetworkSettings"]["Networks"]["bridge"] = {}
    with pytest.raises(safety.BackupSafetyError, match="unexpected_networks"):
        pitr.container_observation(raw)


def args(command, **kw):
    return argparse.Namespace(
        command=command, execute=kw.get("execute", False), confirm=kw.get("confirm", "")
    )


def test_mutating_commands_are_dry_run_unless_executed_and_confirmed():
    assert pitr.authorized(args("status"))
    assert not pitr.authorized(args("pitr01"))
    with pytest.raises(safety.BackupSafetyError, match="confirmation_must_name_the_project"):
        pitr.authorized(args("pitr01", execute=True, confirm="dbresilience_lab"))
    assert pitr.authorized(args("pitr01", execute=True, confirm=safety.PROJECT))
    assert pitr.MUTATING == set(pitr.COMMANDS) - {"status"}


def test_dry_run_prints_plan_without_running_anything(capsys):
    assert pitr.main(["reset-recovery"]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["dry_run"] is True
    assert any("DESTRUCTIVE" in step for step in printed["plan"])


def test_unconfirmed_execution_is_refused_before_any_run(capsys, monkeypatch):
    monkeypatch.setattr(pitr, "Run", lambda *a, **k: pytest.fail("run created"))
    assert pitr.main(["backup", "--execute"]) == 2
    assert "confirmation_must_name_the_project" in capsys.readouterr().err


def test_dry_run_context_cannot_mutate(tmp_path, monkeypatch):
    monkeypatch.setattr(pitr, "RUNS", tmp_path)
    run = pitr.Run("status", execute=False)
    with pytest.raises(safety.BackupSafetyError, match="dry_run_cannot_mutate"):
        run.mutate("anything", ("true",))
    assert not any(tmp_path.iterdir())


class FakeRun:
    def __init__(self):
        self.mutations = []

    def mutate(self, name, argv, **kwargs):
        self.mutations.append(argv)

    def read(self, *a, **k):
        raise AssertionError("unexpected read")


def test_reset_removes_only_disposable_volumes(monkeypatch):
    present = {f"{safety.PROJECT}_{name}": inspect_volume(name) for name in safety.VOLUMES}
    monkeypatch.setattr(pitr, "inspect", lambda run, kind, name: present.get(name))
    run = FakeRun()
    result = pitr.cmd_reset_recovery(run, None)
    removed = [argv[-1] for argv in run.mutations if argv[:3] == ("docker", "volume", "rm")]
    assert removed == result["removed_volumes"]
    assert removed == [f"{safety.PROJECT}_{n}" for n in safety.DISPOSABLE_VOLUMES]
    for protected in ("primary_data", "repository", "wal_archive"):
        assert f"{safety.PROJECT}_{protected}" not in removed


def test_reset_refuses_a_foreign_volume_before_removing_it(monkeypatch):
    present = {f"{safety.PROJECT}_{name}": inspect_volume(name) for name in safety.VOLUMES}
    present[f"{safety.PROJECT}_recovery_data"] = inspect_volume(
        "recovery_data", project="dbresilience_lab"
    )
    monkeypatch.setattr(pitr, "inspect", lambda run, kind, name: present.get(name))
    run = FakeRun()
    with pytest.raises(safety.BackupSafetyError, match="incorrect_volume_labels"):
        pitr.cmd_reset_recovery(run, None)
    assert not [argv for argv in run.mutations if argv[:3] == ("docker", "volume", "rm")]


def test_wal_segment_ordering():
    assert pitr.segment_after("000000010000000000000005", "000000010000000000000004")
    assert not pitr.segment_after("000000010000000000000004", "000000010000000000000004")
    for bad in ("x", "000000020000000000000005"):
        with pytest.raises(safety.BackupSafetyError):
            pitr.segment_after(bad, "000000010000000000000004")


SNAP = {"accounts": [[1, 99000], [2, 101000]], "transfer_ids": ["a", "b"], "ledger_rows": 4}


def test_restore_evaluation_requires_every_check():
    good = pitr.evaluate_restore(SNAP, dict(SNAP), {"ok": True}, pause_state="paused")
    assert good["status"] == "passed"
    for restored, check, pause in (
        (SNAP | {"ledger_rows": 3}, {"ok": True}, "paused"),
        (SNAP, {"ok": False}, "paused"),
        (SNAP, {"ok": True}, "not paused"),
    ):
        assert pitr.evaluate_restore(SNAP, restored, check, pause_state=pause)["status"] == "failed"


def test_pitr01_evaluation_requires_a_included_and_b_excluded():
    kwargs = {"pause_state": "paused", "batch_a": {"a": "t"}}
    passed = pitr.evaluate_pitr01(SNAP, SNAP, {"ok": True}, batch_b={"z": "t"}, **kwargs)
    assert passed["status"] == "passed"
    leaked = pitr.evaluate_pitr01(SNAP, SNAP, {"ok": True}, batch_b={"b": "t"}, **kwargs)
    assert leaked["checks"]["batch_b_excluded"] is False and leaked["status"] == "failed"
    empty = pitr.evaluate_pitr01(SNAP, SNAP, {"ok": True}, batch_b={}, **kwargs)
    assert empty["status"] == "failed"


def test_missing_wal_is_only_passed_by_a_visible_failure():
    fatal = f"FATAL:  {pitr.MISSING_WAL_FATAL}"
    window = "LOG:  database system is ready to accept read-only connections\n"
    ok = pitr.evaluate_missing_wal(
        exit_code=1, running=False, log_text=window + fatal, removed_segment="S"
    )
    # Observed on PostgreSQL 18.6: a brief read-only window before the FATAL is a finding,
    # not a pass/fail criterion.
    assert ok["status"] == "passed" and ok["read_only_window_before_failure"] is True
    for change in (
        {"exit_code": 0},
        {"running": True},
        {"log_text": 'LOG:  recovery stopping at restore point "x"\n' + fatal},
        {"log_text": "LOG:  pausing at the end of recovery\n" + fatal},
        {"log_text": "FATAL:  something else"},
    ):
        values = {"exit_code": 1, "running": False, "log_text": fatal} | change
        result = pitr.evaluate_missing_wal(removed_segment="S", **values)
        assert result["status"] == "failed", change


def test_archive_failure_evaluation():
    seg = "000000010000000000000009"
    before = {"archived_count": 5, "failed_count": 0, "last_failed_wal": None}
    during = {"archived_count": 5, "failed_count": 3, "last_failed_wal": seg}
    after = {"archived_count": 7, "last_archived_wal": "00000001000000000000000A"}
    kwargs = {"segment": seg, "retained": True, "ready_file": True}
    assert pitr.evaluate_archive_failure(before, during, after, **kwargs)["status"] == "passed"
    fake_success = during | {"archived_count": 6}
    result = pitr.evaluate_archive_failure(before, fake_success, after, **kwargs)
    assert result["checks"]["no_false_success"] is False
    not_retained = kwargs | {"retained": False}
    assert (
        pitr.evaluate_archive_failure(before, during, after, **not_retained)["status"] == "failed"
    )


def test_batch_seeds_differ_between_runs_and_batches(tmp_path, monkeypatch):
    monkeypatch.setattr(pitr, "RUNS", tmp_path)
    namespace = argparse.Namespace(seed=1)
    one, two = pitr.Run("seed", execute=False), pitr.Run("seed", execute=False)
    draws = {
        pitr.batch_rng(namespace, run, label).getrandbits(64)
        for run in (one, two)
        for label in ("a", "b")
    }
    assert len(draws) == 4


def test_inspect_output_is_never_written_to_run_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(pitr, "RUNS", tmp_path)
    secret = "f" * 64
    raw = [inspect_container() | {"Config": {"Env": [f"POSTGRES_PASSWORD={secret}"]}}]

    class Done:
        returncode, stdout, stderr = 0, json.dumps(raw), ""

    monkeypatch.setattr(pitr, "run_command", lambda *a, **k: Done)
    run = pitr.Run("up", execute=True)
    assert pitr.inspect(run, "container", pitr.PRIMARY)["Config"]["Env"]
    run.save("passed")
    written = "".join(f.read_text() for f in run.dir.iterdir())
    assert secret not in written and "inspect-container" in written
