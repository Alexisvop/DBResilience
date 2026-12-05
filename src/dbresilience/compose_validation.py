"""Strict allowlist for the resolved Phase 2 Compose model before any startup."""

import json
from copy import deepcopy
from pathlib import Path

from dbresilience.config import ConfigurationError
from dbresilience.crash_safety import EXPERIMENT, PORT, PROJECT, check_config, require
from dbresilience.safety import POSTGRES_IMAGE, ROOT


def approved_compose(config):
    labels = {"org.dbresilience.scope": "phase2", "org.dbresilience.experiment": EXPERIMENT}
    mounts = [{"type": "volume", "source": "pgdata", "target": "/var/lib/postgresql", "volume": {}}]
    for source, target in (
        ("infra/postgres/phase2-bootstrap.sh", "/docker-entrypoint-initdb.d/001-bootstrap.sh"),
        ("infra/postgres/001-bootstrap.sh", "/opt/dbresilience/001-bootstrap.sh"),
        ("sql", "/opt/dbresilience/sql"),
    ):
        mounts.append(
            {
                "type": "bind",
                "source": str(ROOT / source),
                "target": target,
                "read_only": True,
                "bind": {},
            }
        )
    return {
        "name": PROJECT,
        "services": {
            "postgres": {
                "image": POSTGRES_IMAGE,
                "labels": labels,
                "environment": {
                    "POSTGRES_USER": "dbresilience_admin",
                    "POSTGRES_DB": "dbresilience",
                    "POSTGRES_PASSWORD": config.admin_password,
                    "POSTGRES_INITDB_ARGS": "--auth-host=scram-sha-256 --auth-local=scram-sha-256",
                    "DBR_APP_PASSWORD": config.app_password,
                    "DBR_LAB_TOKEN": config.token,
                    "DBR_PROJECT": PROJECT,
                },
                "ports": [
                    {
                        "mode": "ingress",
                        "host_ip": "127.0.0.1",
                        "target": 5432,
                        "published": str(PORT),
                        "protocol": "tcp",
                    }
                ],
                "volumes": mounts,
                "networks": {"lab": None},
                "restart": "no",
                "mem_limit": "536870912",
                "shm_size": "134217728",
                "stop_grace_period": "2m0s",
                "healthcheck": {
                    "test": [
                        "CMD-SHELL",
                        "pg_isready -h 127.0.0.1 -p 5432 -U dbresilience_admin -d dbresilience",
                    ],
                    "interval": "2s",
                    "timeout": "3s",
                    "retries": 30,
                    "start_period": "10s",
                },
            }
        },
        "networks": {"lab": {"name": f"{PROJECT}_lab", "driver": "bridge", "labels": labels}},
        "volumes": {"pgdata": {"name": config.volume, "labels": labels}},
    }


def validate_compose(rendered, config):
    """Only known renderer defaults are normalized; unknown fields fail closed."""
    check_config(config)
    try:
        actual = deepcopy(rendered)
        service = actual["services"]["postgres"]
        for name in ("command", "entrypoint"):
            if name in service and service[name] is None:
                del service[name]
        for name in ("mem_limit", "shm_size"):
            if type(service.get(name)) is int:
                service[name] = str(service[name])
        for resource in (actual["networks"]["lab"], actual["volumes"]["pgdata"]):
            if resource.get("external") is False:
                del resource["external"]
        network = actual["networks"]["lab"]
        if network.get("ipam") == {}:
            del network["ipam"]
        volume = actual["volumes"]["pgdata"]
        if volume.get("driver") == "local":
            del volume["driver"]
        for mount in service["volumes"]:
            if mount.get("type") == "bind":
                path = Path(mount["source"])
                require(
                    path.is_absolute()
                    and path.resolve() == path
                    and path.is_relative_to(ROOT)
                    and path.exists(),
                    "Initialization bind source must be an existing project path without symlinks.",
                )
                if mount.get("bind") == {"create_host_path": False}:
                    mount["bind"] = {}
        service["volumes"].sort(key=lambda m: m["target"])
        expected = approved_compose(config)
        expected["services"]["postgres"]["volumes"].sort(key=lambda m: m["target"])
        require(
            json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "Resolved Compose differs from the approved isolated configuration.",
        )
    except (KeyError, TypeError, AttributeError, ValueError):
        # Never include a rendered value: the model contains passwords and the private marker.
        raise ConfigurationError(
            "Invalid or unapproved resolved Phase 2 Compose configuration."
        ) from None
