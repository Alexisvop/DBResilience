import copy
import json
import os
import signal
import subprocess
from dataclasses import replace
from unittest.mock import MagicMock, Mock

import pytest

from dbresilience import crash_safety as guard
from dbresilience.config import Config, ConfigurationError
from dbresilience.database import assert_lab
from dbresilience.safety import POSTGRES_IMAGE, ROOT, compose_command


def config():
    return Config(55434, "a", "b", "c", project=guard.PROJECT, phase=2)


def resources():
    labels = {
        "com.docker.compose.project": guard.PROJECT,
        "org.dbresilience.scope": "phase2",
        "org.dbresilience.experiment": "wal-crash",
    }
    data = {
        "id": "a" * 64,
        "name": f"/{guard.PROJECT}-postgres-1",
        "image": POSTGRES_IMAGE,
        "labels": {**labels, "com.docker.compose.service": "postgres"},
        "ports": {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": "55434"}]},
        "privileged": False,
        "pid_mode": "",
        "restart": {"Name": "no"},
        "network_mode": f"{guard.PROJECT}_lab",
        "networks": {f"{guard.PROJECT}_lab": {}},
        "state": {"Status": "running", "Health": {"Status": "healthy"}},
        "mounts": [
            {
                "Type": "volume",
                "Name": config().volume,
                "Destination": "/var/lib/postgresql",
                "RW": True,
            }
        ],
    }
    for source, dest in (
        ("infra/postgres/phase2-bootstrap.sh", "/docker-entrypoint-initdb.d/001-bootstrap.sh"),
        ("infra/postgres/001-bootstrap.sh", "/opt/dbresilience/001-bootstrap.sh"),
        ("sql", "/opt/dbresilience/sql"),
    ):
        data["mounts"].append(
            {"Type": "bind", "Source": str(ROOT / source), "Destination": dest, "RW": False}
        )
    volume = {
        "Name": config().volume,
        "Driver": "local",
        "Options": None,
        "Labels": {**labels, "com.docker.compose.volume": "pgdata"},
    }
    network = {
        "Name": f"{guard.PROJECT}_lab",
        "Driver": "bridge",
        "Labels": {**labels, "com.docker.compose.network": "lab"},
    }
    return data, volume, network


def test_valid_phase2_is_separate_from_default():
    guard.validate_resources(config(), *resources(), running=True)
    assert "compose.phase2.yaml" in compose_command(config())[-1]
    assert Config(55432, "a", "b", "c").phase == 1


@pytest.mark.parametrize(
    "path,value",
    [
        ((0, "labels", "org.dbresilience.experiment"), "other"),
        ((0, "labels", "org.dbresilience.scope"), "phase1"),
        ((0, "labels", "com.docker.compose.project"), "dbresilience_lab"),
        ((0, "labels", "com.docker.compose.service"), "other"),
        ((0, "name"), "/dbresilience_fresh_phase1_20261024-postgres-1"),
        ((0, "id"), "short-id"),
        ((0, "image"), "postgres:18"),
        ((0, "ports"), {}),
        ((0, "privileged"), True),
        ((0, "pid_mode"), "host"),
        ((0, "restart", "Name"), "always"),
        ((0, "network_mode"), "host"),
        ((0, "networks"), {}),
        ((0, "mounts"), []),
        ((0, "mounts", 0, "Name"), "dbresilience_lab_pgdata"),
        ((0, "mounts", 1, "RW"), True),
        ((0, "state", "Status"), "restarting"),
        ((0, "state", "Paused"), True),
        ((0, "state", "Health", "Status"), "unhealthy"),
        ((1, "Labels", "org.dbresilience.scope"), "phase1"),
        ((1, "Name"), "unrelated"),
        ((1, "Options"), {"device": "/private"}),
        ((2, "Labels", "org.dbresilience.experiment"), "other"),
        ((2, "Driver"), "host"),
    ],
)
def test_unsafe_resources_are_rejected(path, value):
    parts = copy.deepcopy(resources())
    target = parts
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ConfigurationError):
        guard.validate_resources(config(), *parts, running=True)


@pytest.mark.parametrize("count", [0, 2])
def test_ambiguous_selection_is_rejected_without_inspection(monkeypatch, count):
    calls = []

    def fake(*args):
        calls.append(args)
        return "\n".join(["a" * 64] * count)

    monkeypatch.setattr(guard, "docker", fake)
    with pytest.raises(ConfigurationError):
        guard.inspect_target(config())
    assert len(calls) == 1


@pytest.mark.parametrize(
    "project,phase",
    [(guard.PROJECT, 1), ("dbresilience_lab", 2), (guard.PROJECT, 3), (guard.PROJECT, True)],
)
def test_phase_cannot_cross_project_boundary(project, phase):
    with pytest.raises(ConfigurationError):
        replace(config(), project=project, phase=phase)


def test_phase_marker_must_match():
    c = config()
    conn = MagicMock()
    row = {
        "project": c.project,
        "phase": 2,
        "token": c.token,
        "database_name": c.database,
        "actual": c.database,
    }
    conn.execute.return_value.fetchone.return_value = row
    assert_lab(conn, c)
    row["phase"] = 1
    with pytest.raises(ConfigurationError):
        assert_lab(conn, c)


def test_dry_run_never_invokes_docker(monkeypatch):
    plan = Mock(return_value={"command": ["docker", "kill", "a"]})
    docker, revalidate = Mock(), Mock()
    monkeypatch.setattr(guard, "fault_plan", plan)
    monkeypatch.setattr(guard, "docker", docker)
    monkeypatch.setattr(guard, "verify_target", revalidate)
    assert guard.inject(config(), "a", "1", execute=False)["executed"] is False
    plan.assert_called_once_with(config(), "a", "1")
    docker.assert_not_called()
    revalidate.assert_not_called()


@pytest.mark.parametrize("execute", ["false", "true", 1, 0, None, [], {}, object()])
def test_inject_rejects_non_boolean_authorization_before_resource_access(monkeypatch, execute):
    spies = []
    for module, name in (
        (guard, "fault_plan"),
        (guard, "verify_target"),
        (guard, "docker"),
        (guard, "run_command"),
        (subprocess, "Popen"),
        (os, "kill"),
        (os, "killpg"),
        (signal, "raise_signal"),
    ):
        spy = Mock(side_effect=AssertionError("Malformed authorization caused a side effect"))
        monkeypatch.setattr(module, name, spy)
        spies.append(spy)
    with pytest.raises(ConfigurationError, match="explicit boolean"):
        guard.inject(object(), "uninspected-container", "uninspected-cluster", execute=execute)
    assert all(spy.call_count == 0 for spy in spies)


def test_inject_true_executes_only_the_validated_plan_after_revalidation(monkeypatch):
    target = {"container_id": "a" * 64, "cluster_identifier": "123"}
    command = ["docker", "kill", "--signal", "SIGKILL", target["container_id"]]
    calls = []

    def plan(*args):
        calls.append("plan")
        return {"target": target, "command": command}

    def revalidate(c):
        calls.append("revalidate")
        return target

    def docker(*args):
        calls.append(("docker", args))
        return "synthetic execution only"

    monkeypatch.setattr(guard, "fault_plan", plan)
    monkeypatch.setattr(guard, "verify_target", revalidate)
    monkeypatch.setattr(guard, "docker", docker)
    result = guard.inject(config(), target["container_id"], "123", execute=True)
    assert calls == ["plan", "revalidate", ("docker", tuple(command[1:]))]
    assert result["executed"] is True and result["output"] == "synthetic execution only"


def test_inject_true_refuses_changed_target_without_execution(monkeypatch):
    monkeypatch.setattr(guard, "fault_plan", lambda *a: {"target": {"container_id": "original"}})
    monkeypatch.setattr(guard, "verify_target", lambda c: {"container_id": "replacement"})
    docker = Mock()
    monkeypatch.setattr(guard, "docker", docker)
    with pytest.raises(ConfigurationError, match="Target changed"):
        guard.inject(config(), "original", "123", execute=True)
    docker.assert_not_called()


def test_inject_true_preserves_plan_rejection_without_execution(monkeypatch):
    plan = Mock(side_effect=ConfigurationError("Synthetic unsafe target"))
    docker, revalidate = Mock(), Mock()
    monkeypatch.setattr(guard, "fault_plan", plan)
    monkeypatch.setattr(guard, "docker", docker)
    monkeypatch.setattr(guard, "verify_target", revalidate)
    with pytest.raises(ConfigurationError, match="unsafe target"):
        guard.inject(config(), "a", "123", execute=True)
    docker.assert_not_called()
    revalidate.assert_not_called()


@pytest.mark.parametrize(
    "changed", ["container_id", "cluster_identifier", "image_id", "volume_created_at"]
)
def test_enrolled_identity_change_is_rejected(monkeypatch, tmp_path, changed):
    c = replace(config(), env_file=tmp_path / ".env")
    data, vol, _ = resources()
    data["image_id"] = "image"
    vol["CreatedAt"] = "date"
    target = {
        "container_id": data["id"],
        "cluster_identifier": "123",
        "project": guard.PROJECT,
        "volume": c.volume,
        "port": c.port,
        "image": POSTGRES_IMAGE,
        "image_id": "image",
        "volume_created_at": "date",
    }
    target[changed] = "456"
    guard.receipt_path(c).write_text(json.dumps(target))
    monkeypatch.setattr(guard, "inspect_target", lambda *a, **kw: (data, vol))
    monkeypatch.setattr(guard, "cluster_identity", lambda c: "123")
    with pytest.raises(ConfigurationError):
        guard.verify_target(c)


def test_offline_identity_is_only_for_recovery(monkeypatch):
    data, vol, net = resources()
    data["state"] = {"Status": "exited"}
    guard.validate_resources(config(), data, vol, net, running=False)
    with pytest.raises(ConfigurationError):
        guard.validate_resources(config(), data, vol, net, running=True)


def test_recovery_refuses_changed_identity_before_start(monkeypatch):
    from dbresilience import experiments

    monkeypatch.setattr(experiments, "verify_target", lambda *a, **kw: {"container_id": "new"})
    monkeypatch.setattr(experiments, "docker", lambda *a: pytest.fail("Unexpected recovery start"))
    with pytest.raises(ConfigurationError):
        experiments.recover(config(), {"container_id": "old"}, None, "timestamp")


def test_docker_errors_fail_closed(monkeypatch):
    result = MagicMock(returncode=1, stdout="", stderr="private daemon diagnostic")
    monkeypatch.setattr(guard, "run_command", lambda *a, **kw: result)
    with pytest.raises(ConfigurationError) as error:
        guard.docker("inspect", "invalid")
    assert "private daemon" not in str(error.value)


def test_fault_plan_rejects_wrong_expected_id_before_integrity(monkeypatch):
    monkeypatch.setattr(
        guard, "verify_target", lambda c: {"container_id": "a", "cluster_identifier": "1"}
    )
    monkeypatch.setattr(guard, "verify", lambda c: pytest.fail("Unexpected database query"))
    with pytest.raises(ConfigurationError):
        guard.fault_plan(config(), "b", "1")


def test_crash_collection_skip_never_loads_database_config():
    import os
    import subprocess
    import sys

    probe = """
import pytest
from dbresilience.config import Config
def forbidden(*args, **kwargs):
    pytest.fail('Skipped crash test requested configuration')
Config.load = forbidden
raise SystemExit(pytest.main(['tests/crash', '-q', '-p', 'no:cacheprovider']))
"""
    result = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "DBR_CRASH_TESTS": "0", "PYTEST_ADDOPTS": ""},
    )
    assert result.returncode == 0
    assert "4 skipped" in result.stdout
