import importlib.util
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

import pytest

from dbresilience import compose_validation as compose
from dbresilience import experiments
from dbresilience.config import Config, ConfigurationError

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "bootstrap_under_test", ROOT / "scripts/bootstrap_phase2.py"
)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


@pytest.mark.parametrize("scenario", ["TYPO", "", "../CR-02", None, 42, True, [], {}, b"CR-02"])
@pytest.mark.parametrize("execute", [False, True])
def test_direct_call_rejects_unknown_scenario_before_every_side_effect(
    monkeypatch, scenario, execute
):
    spies = {}
    for name in ("verify_target", "apply", "snapshot", "Record", "inject", "docker"):
        spies[name] = Mock(side_effect=AssertionError("Rejected input caused a side effect"))
        monkeypatch.setattr(experiments, name, spies[name])
    with pytest.raises(ConfigurationError):
        experiments.run_scenario(None, scenario, ROOT, execute=execute, container="a", cluster="1")
    assert all(spy.call_count == 0 for spy in spies.values())


@pytest.mark.parametrize("scenario", ["CR-02", "CR-LOAD"])
@pytest.mark.parametrize(
    "execute,container,cluster",
    [
        (False, "a", "1"),
        (True, None, "1"),
        (True, "a", None),
        (True, "", "1"),
        (True, "a", ""),
        ("false", "a", "1"),
        (1, "a", "1"),
    ],
)
def test_destructive_request_requires_explicit_complete_authorization(
    monkeypatch, scenario, execute, container, cluster
):
    denied = Mock(side_effect=AssertionError("Rejected request accessed resources"))
    for name in ("verify_target", "Record", "apply", "snapshot", "inject", "docker"):
        monkeypatch.setattr(experiments, name, denied)
    with pytest.raises(ConfigurationError):
        experiments.run_scenario(
            None, scenario, ROOT, execute=execute, container=container, cluster=cluster
        )
    denied.assert_not_called()


@pytest.mark.parametrize("container,cluster", [("other", "1"), ("a", "other")])
def test_wrong_target_never_creates_evidence_or_mutates(monkeypatch, container, cluster):
    monkeypatch.setattr(
        experiments, "verify_target", lambda c: {"container_id": "a", "cluster_identifier": "1"}
    )
    denied = Mock(side_effect=AssertionError("Wrong identity caused a mutation"))
    for name in ("Record", "apply", "snapshot", "inject", "docker"):
        monkeypatch.setattr(experiments, name, denied)
    with pytest.raises(ConfigurationError):
        experiments.run_scenario(
            None, "CR-LOAD", ROOT, execute=True, container=container, cluster=cluster
        )
    denied.assert_not_called()


@pytest.fixture
def model(monkeypatch, tmp_path):
    monkeypatch.setattr(compose, "ROOT", tmp_path)
    for name in ("infra/postgres/phase2-bootstrap.sh", "infra/postgres/001-bootstrap.sh"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# synthetic init script\n")
    (tmp_path / "sql").mkdir()
    config = Config(
        55434, "a" * 64, "b" * 64, "c" * 64, project="dbresilience_phase2_crash", phase=2
    )
    return config, compose.approved_compose(config)


@pytest.mark.parametrize(
    "path,value",
    [
        (("name",), "dbresilience_lab"),
        (("services", "extra"), {}),
        (("configs",), {}),
        (("services", "postgres", "image"), "postgres:18"),
        (("services", "postgres", "labels", "org.dbresilience.scope"), "phase1"),
        (("services", "postgres", "labels", "unexpected"), "value"),
        (("volumes", "pgdata", "name"), "dbresilience_lab_pgdata"),
        (("volumes", "pgdata", "external"), True),
        (("volumes", "pgdata", "driver_opts"), {"device": "protected"}),
        (("networks", "lab", "external"), True),
        (("networks", "lab", "driver"), "host"),
        (("services", "postgres", "volumes", 0, "source"), "protected"),
        (("services", "postgres", "volumes", 1, "read_only"), False),
        (("services", "postgres", "volumes", 1, "target"), "/wrong-init"),
        (("services", "postgres", "volumes", 1, "bind"), {"create_host_path": True}),
        (("services", "postgres", "ports", 0, "host_ip"), "0.0.0.0"),
        (("services", "postgres", "ports", 0, "target"), 5433),
        (("services", "postgres", "ports", 0, "protocol"), "udp"),
        (("services", "postgres", "network_mode"), "host"),
        (("services", "postgres", "networks"), {"other": None}),
        (("services", "postgres", "pid"), "host"),
        (("services", "postgres", "ipc"), "host"),
        (("services", "postgres", "privileged"), True),
        (("services", "postgres", "cap_add"), ["SYS_ADMIN"]),
        (("services", "postgres", "devices"), ["synthetic-device"]),
        (("services", "postgres", "device_requests"), [{}]),
        (("services", "postgres", "security_opt"), ["unconfined"]),
        (("services", "postgres", "unknown_security_field"), False),
        (("services", "postgres", "entrypoint"), ["other"]),
        (("services", "postgres", "command"), ["postgres", "-c", "fsync=off"]),
        (("services", "postgres", "environment", "POSTGRES_INITDB_ARGS"), "--auth-host=trust"),
        (("services", "postgres", "environment", "DBR_APP_PASSWORD"), "wrong-synthetic-value"),
        (("services", "postgres", "environment", "PGDATA"), "/unexpected"),
        (("services", "postgres", "healthcheck", "test"), ["CMD", "true"]),
    ],
)
def test_unapproved_rendered_model_never_invokes_startup(monkeypatch, model, path, value):
    config, rendered = model
    target = rendered
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value
    docker = Mock(side_effect=AssertionError("Unsafe preflight invoked Docker startup"))
    monkeypatch.setattr(bootstrap, "docker", docker)
    with pytest.raises(ConfigurationError):
        bootstrap.start_lab(config, rendered)
    docker.assert_not_called()


@pytest.mark.parametrize("addition", ["port", "mount", "socket", "protected_pgdata"])
def test_extra_ports_and_mounts_fail_before_up(monkeypatch, model, addition, tmp_path):
    config, rendered = model
    service = rendered["services"]["postgres"]
    if addition == "port":
        service["ports"].append({"host_ip": "0.0.0.0", "target": 5432, "published": "55555"})
    else:
        service["volumes"].append(
            {
                "type": "bind",
                "source": str(tmp_path / addition),
                "target": "/var/lib/postgresql"
                if addition == "protected_pgdata"
                else "/var/run/docker.sock",
                "read_only": False,
            }
        )
    docker = Mock()
    monkeypatch.setattr(bootstrap, "docker", docker)
    with pytest.raises(ConfigurationError):
        bootstrap.start_lab(config, rendered)
    docker.assert_not_called()


def test_approved_model_and_known_renderer_defaults_are_accepted(model):
    config, rendered = model
    original = deepcopy(rendered)
    service = rendered["services"]["postgres"]
    service.update(command=None, entrypoint=None, mem_limit=536870912)
    rendered["networks"]["lab"]["ipam"] = {}
    rendered["volumes"]["pgdata"].update(driver="local", external=False)
    compose.validate_compose(rendered, config)
    assert original != rendered
    assert service["environment"]["POSTGRES_PASSWORD"] == config.admin_password


def test_preflight_error_never_displays_environment_values(model):
    config, rendered = model
    rendered["services"]["postgres"]["environment"]["POSTGRES_PASSWORD"] = "unexpected"
    with pytest.raises(ConfigurationError) as error:
        compose.validate_compose(rendered, config)
    assert config.admin_password not in str(error.value)
    assert "unexpected" not in str(error.value)


def test_startup_consumes_only_the_validated_rendered_snapshot(monkeypatch, model):
    import json

    config, rendered = model
    docker = Mock(return_value="synthetic startup only")
    monkeypatch.setattr(bootstrap, "docker", docker)
    assert bootstrap.start_lab(config, rendered) == "synthetic startup only"
    args, kwargs = docker.call_args
    assert "up" in args and args[args.index("--file") + 1] == "-"
    assert json.loads(kwargs["input_text"]) == rendered


def test_existing_private_configuration_blocks_bootstrap_without_docker(monkeypatch, tmp_path):
    monkeypatch.setattr(bootstrap, "ROOT", tmp_path)
    private = tmp_path / ".local/phase2"
    private.mkdir(mode=0o700, parents=True)
    (tmp_path / ".local").chmod(0o700)
    original = private / ".env"
    original.write_text("synthetic retained configuration")
    original.chmod(0o600)
    docker = Mock()
    monkeypatch.setattr(bootstrap, "docker", docker)
    with pytest.raises(ConfigurationError):
        bootstrap.main()
    docker.assert_not_called()
    assert original.read_text() == "synthetic retained configuration"
