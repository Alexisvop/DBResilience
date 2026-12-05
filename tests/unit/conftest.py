"""Safe unit tests never contact live PostgreSQL, Docker or experiment clients."""

import subprocess
from pathlib import Path

import psycopg
import pytest
from psycopg import generators

from dbresilience.backup_safety import Identity


@pytest.fixture(autouse=True)
def deny_live_resources(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Unit test attempted a live PostgreSQL connection")

    original_popen = subprocess.Popen

    def guarded_popen(command, *args, **kwargs):
        words = command if isinstance(command, (list, tuple)) else command.split()
        if words and Path(words[0]).name in {
            "docker",
            "systemctl",
            "journalctl",
            "ip",
            "psql",
            "pg_ctl",
            "pgbackrest",
            "postgres",
        }:
            pytest.fail("Unit test attempted a live infrastructure command")
        if "dbresilience.experiment_client" in words:
            pytest.fail("Unit test attempted to launch an actual experiment client")
        if "dbresilience-runtime-helper" in words:
            pytest.fail("Unit test attempted to launch the actual runtime cleanup helper")
        return original_popen(command, *args, **kwargs)

    monkeypatch.setattr(psycopg, "connect", denied)
    monkeypatch.setattr(generators, "connect", denied)
    monkeypatch.setattr(subprocess, "Popen", guarded_popen)
    for name in ("DBR_INTEGRATION", "DBR_RESTART", "DBR_PHASE2_TESTS", "DBR_CRASH_TESTS"):
        monkeypatch.setenv(name, "0")


@pytest.fixture
def identity():
    return Identity("dbresilience_pitr", "pitr", "8888888888888888888")


@pytest.fixture
def metadata(identity):
    # Native info shape, deliberately synthetic; never saved as experimental evidence.
    return [
        {
            "name": "pitr",
            "status": {"code": 0},
            "repo": [{"key": 1, "cipher": "none", "status": {"code": 0, "message": "ok"}}],
            "db": [
                {"id": 1, "repo-key": 1, "system-id": int(identity.cluster_id), "version": "18"}
            ],
            "backup": [
                {
                    "label": "20261026-120000F",
                    "type": "full",
                    "error": False,
                    "database": {"id": 1, "repo-key": 1},
                    "timestamp": {"start": 1793016000, "stop": 1793016060},
                    "archive": {
                        "start": "000000010000000000000001",
                        "stop": "000000010000000000000002",
                    },
                }
            ],
        }
    ]
