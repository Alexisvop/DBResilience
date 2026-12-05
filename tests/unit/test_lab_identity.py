import json
from dataclasses import replace
from unittest.mock import MagicMock

import pytest

from dbresilience import safety
from dbresilience.config import Config, ConfigurationError
from dbresilience.database import assert_lab


def identity_parts(config):
    return [
        {
            "com.docker.compose.project": config.project,
            "com.docker.compose.service": "postgres",
            "org.dbresilience.scope": "phase1",
        },
        [{"Type": "volume", "Name": config.volume, "Destination": "/var/lib/postgresql"}],
        {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(config.port)}]},
        "postgres:18.6-bookworm@sha256:"
        "bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc",
    ]


@pytest.mark.parametrize("project", ["dbresilience_lab", "dbresilience_fresh_phase1"])
def test_explicit_identity_and_volume_are_verified(monkeypatch, tmp_path, project):
    config = Config(55433, "a", "b", "c", project=project, env_file=tmp_path / ".env")
    labels = {
        "com.docker.compose.project": project,
        "com.docker.compose.volume": "pgdata",
        "org.dbresilience.scope": "phase1",
    }
    calls = []
    responses = iter(
        ["container", "\n".join(map(json.dumps, identity_parts(config))), json.dumps(labels)]
    )

    def output(command):
        calls.append(command)
        return next(responses)

    monkeypatch.setattr(safety, "docker_output", output)
    assert safety.assert_container(config) == "container"
    assert calls[0] == [*safety.compose_command(config), "ps", "--all", "--quiet", "postgres"]
    assert str(config.env_file.resolve()) in calls[0]
    assert calls[2][-1] == config.volume


@pytest.mark.parametrize(
    "field", ["project", "service", "scope", "port", "mount", "image", "socket"]
)
def test_distinct_lab_rejects_unexpected_container(monkeypatch, field):
    config = Config(55433, "a", "b", "c", project="dbresilience_fresh_phase1")
    parts = identity_parts(config)
    if field in {"project", "service", "scope"}:
        key = {
            "project": "com.docker.compose.project",
            "service": "com.docker.compose.service",
            "scope": "org.dbresilience.scope",
        }[field]
        parts[0][key] = "dbresilience_lab"
    elif field == "port":
        parts[2]["5432/tcp"][0]["HostPort"] = "55432"
    elif field == "mount":
        parts[1][0]["Name"] = "dbresilience_lab_pgdata"
    elif field == "socket":
        parts[1].append({"Type": "bind", "Source": "/var/run/docker.sock"})
    else:
        parts[3] = "postgres:18"
    responses = iter(["container", "\n".join(map(json.dumps, parts))])
    monkeypatch.setattr(safety, "docker_output", lambda _: next(responses))
    with pytest.raises(ConfigurationError):
        safety.assert_container(config)


@pytest.mark.parametrize("field", ["project", "volume", "scope", "missing"])
def test_volume_labels_fail_closed(monkeypatch, field):
    config = Config(55433, "a", "b", "c", project="dbresilience_fresh_phase1")
    labels = {
        "com.docker.compose.project": config.project,
        "com.docker.compose.volume": "pgdata",
        "org.dbresilience.scope": "phase1",
    }
    if field == "missing":
        labels = None
    else:
        key = {
            "project": "com.docker.compose.project",
            "volume": "com.docker.compose.volume",
            "scope": "org.dbresilience.scope",
        }[field]
        labels[key] = "unexpected"
    responses = iter(
        ["container", "\n".join(map(json.dumps, identity_parts(config))), json.dumps(labels)]
    )
    monkeypatch.setattr(safety, "docker_output", lambda _: next(responses))
    with pytest.raises(ConfigurationError, match="Volume identity"):
        safety.assert_container(config)


@pytest.mark.parametrize(
    "project",
    [
        "",
        "production",
        "dbresilience_",
        "dbresilience_UPPER",
        "dbresilience_a/b",
        "dbresilience_" + "a" * 36,
    ],
)
def test_invalid_project_is_rejected(project):
    with pytest.raises(ConfigurationError):
        Config(55433, "a", "b", "c", project=project)


@pytest.mark.parametrize("field", ["project", "phase", "token", "database_name", "actual"])
def test_database_identity_mismatch_is_rejected(field):
    config = Config(55433, "a", "b", "c", project="dbresilience_fresh_phase1")
    row = dict(
        project=config.project,
        phase=1,
        token=config.token,
        database_name=config.database,
        actual=config.database,
    )
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = row
    assert_lab(conn, config)
    row[field] = "unexpected"
    with pytest.raises(ConfigurationError):
        assert_lab(conn, config)


def test_private_config_selects_identity_without_changing_original(monkeypatch, tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        "DBR_PORT=55433\nDBR_PROJECT=dbresilience_fresh_phase1\n"
        f"DBR_APP_PASSWORD={'a' * 64}\nDBR_ADMIN_PASSWORD={'b' * 64}\nDBR_LAB_TOKEN={'c' * 64}\n"
    )
    path.chmod(0o600)
    monkeypatch.setenv("DBR_ENV_FILE", str(path))
    config = Config.load()
    assert config.project == "dbresilience_fresh_phase1" and config.port == 55433
    assert config.env_file == path.resolve()
    assert config.volume == "dbresilience_fresh_phase1_pgdata"
    assert replace(config, database="dbresilience_test").project == config.project
    assert Config(55432, "a", "b", "c").project == "dbresilience_lab"
