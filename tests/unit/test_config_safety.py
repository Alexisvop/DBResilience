import json
import os
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from dbresilience import safety
from dbresilience.config import Config, ConfigurationError
from dbresilience.database import assert_lab


def write_config(path, port="55432"):
    path.write_text(
        f"DBR_PORT={port}\nDBR_APP_PASSWORD={'a' * 64}\n"
        f"DBR_ADMIN_PASSWORD={'b' * 64}\nDBR_LAB_TOKEN={'c' * 64}\n"
    )
    path.chmod(0o600)


def test_config_keeps_secrets_out_of_repr(tmp_path):
    path = tmp_path / ".env"
    write_config(path)
    config = Config.load(path)
    assert "a" * 64 not in repr(config) and "b" * 64 not in repr(config)
    assert "c" * 64 not in repr(config)
    assert Config.load(path, test=True).database == "dbresilience_test"


@pytest.mark.parametrize("port", ["0", "543", "65536", "invalid"])
def test_unsafe_ports_are_rejected(tmp_path, port):
    path = tmp_path / ".env"
    write_config(path, port)
    with pytest.raises(ConfigurationError):
        Config.load(path)


def test_public_config_permissions_are_rejected(tmp_path):
    path = tmp_path / ".env"
    write_config(path)
    path.chmod(0o644)
    with pytest.raises(ConfigurationError):
        Config.load(path)


def test_symlink_config_is_rejected(tmp_path):
    path = tmp_path / "private"
    write_config(path)
    link = tmp_path / ".env"
    link.symlink_to(path)
    with pytest.raises(ConfigurationError):
        Config.load(link)


def test_marker_mismatch_fails_closed():
    conn = MagicMock()
    conn.execute.return_value.fetchone.return_value = {
        "project": "other",
        "phase": 1,
        "token": "x",
        "database_name": "dbresilience",
        "actual": "dbresilience",
    }
    config = Config(55432, "a", "b", "c")
    with pytest.raises(ConfigurationError):
        assert_lab(conn, config)
    with pytest.raises(ConfigurationError):
        assert_lab(conn, replace(config, database="production"))


def test_missing_container_fails_closed(monkeypatch):
    monkeypatch.setattr(safety, "docker_output", lambda _: "")
    with pytest.raises(ConfigurationError):
        safety.assert_container(Config(55432, "a", "b", "c"))


@pytest.mark.parametrize("field", ["project", "service", "scope", "port", "mount", "image"])
def test_wrong_container_identity_fails_closed(monkeypatch, field):
    labels = {
        "com.docker.compose.project": "dbresilience_lab",
        "com.docker.compose.service": "postgres",
        "org.dbresilience.scope": "phase1",
    }
    mounts = [
        {"Type": "volume", "Name": "dbresilience_lab_pgdata", "Destination": "/var/lib/postgresql"}
    ]
    ports = {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": "55432"}]}
    image = "postgres:18.6-bookworm@sha256:" + (
        "bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc"
    )
    parts = deepcopy([labels, mounts, ports, image])
    if field in {"project", "service", "scope"}:
        key = {
            "project": "com.docker.compose.project",
            "service": "com.docker.compose.service",
            "scope": "org.dbresilience.scope",
        }[field]
        parts[0][key] = "unrelated"
    elif field == "port":
        parts[2]["5432/tcp"][0]["HostIp"] = "0.0.0.0"
    elif field == "mount":
        parts[1][0]["Name"] = "unrelated_data"
    else:
        parts[3] = "postgres:18"
    responses = iter(["container-id", "\n".join(json.dumps(part) for part in parts)])
    monkeypatch.setattr(safety, "docker_output", lambda _: next(responses))
    with pytest.raises(ConfigurationError):
        safety.assert_container(Config(55432, "a", "b", "c"))


def test_source_has_only_phase1_infrastructure():
    root = Path(__file__).resolve().parents[2]
    compose = (root / "compose.yaml").read_text()
    assert "127.0.0.1:" in compose
    assert ":/var/lib/postgresql\n" in compose
    assert "docker.sock" not in compose and "privileged:" not in compose
    assert "sha256:" in compose
    assert ".env" in (root / ".gitignore").read_text().splitlines()
    if (root / ".env").exists():
        assert os.stat(root / ".env").st_mode & 0o077 == 0


def test_connection_failure_traceback_does_not_expose_credentials(monkeypatch):
    import traceback

    import psycopg

    from dbresilience import database

    secret = "sentinel-private-password"
    monkeypatch.setattr(
        database.psycopg,
        "connect",
        MagicMock(side_effect=psycopg.OperationalError(f"password={secret}")),
    )
    with pytest.raises(psycopg.OperationalError) as error:
        database.connect(Config(55432, secret, "admin", "token"))
    formatted = "".join(traceback.format_exception(error.value))
    assert secret not in formatted
    assert "Cannot connect" in formatted
