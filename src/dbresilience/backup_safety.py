"""Phase 3 PITR guards: validate observed identities before any controller action."""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath

PROJECT = "dbresilience_pitr"
STANZA = "pitr"
VERSION = "2.60.0"
IMAGE = "dbresilience-pitr:pg18.6-pgbackrest2.60.0"
PORTS = {"primary": 55437, "recovery": 55438}
PRIMARY_DATA = "/var/lib/postgresql/18/docker"
RECOVERY_DATA = "/var/lib/postgresql/18/recovery"
REPOSITORY = "/var/lib/pgbackrest"
PROTECTED_CLUSTERS = {"7700042295218901035", "7700126836146188331", "7700426461194825772"}
# Logical volume -> role label. Only restore destinations and repository copies are disposable.
VOLUMES = {
    "primary_data": "primary",
    "repository": "repository",
    "wal_archive": "archive",
    "recovery_data": "recovery",
    "pitr02_repository": "pitr02",
    "pitr02_wal_archive": "pitr02",
}
DISPOSABLE_VOLUMES = ("recovery_data", "pitr02_repository", "pitr02_wal_archive")


class BackupSafetyError(ValueError):
    """A fixed diagnostic code, without untrusted subprocess or credential content."""


def require(condition, code):
    if not condition:
        raise BackupSafetyError(code)


def execution_flag(value):
    require(type(value) is bool, "execution_flag_must_be_boolean")


@dataclass(frozen=True)
class Identity:
    """The repository is bound to the cluster through pgBackRest's recorded system-id."""

    project: str
    stanza: str
    cluster_id: str
    postgres_major: int = 18
    pgbackrest_version: str = VERSION

    def validate(self):
        require(self.project == PROJECT, "unapproved_project")
        require(self.stanza == STANZA, "wrong_stanza")
        require(type(self.postgres_major) is int and self.postgres_major == 18, "wrong_major")
        require(self.pgbackrest_version == VERSION, "unsupported_pgbackrest_version")
        require(
            type(self.cluster_id) is str
            and re.fullmatch(r"[1-9][0-9]{15,19}", self.cluster_id)
            and self.cluster_id not in PROTECTED_CLUSTERS,
            "unapproved_cluster",
        )


def labels(role):
    return {
        "com.docker.compose.project": PROJECT,
        "org.dbresilience.scope": "phase3",
        "org.dbresilience.experiment": "physical-pitr",
        "org.dbresilience.role": role,
    }


def validate_container(observation, service, *, state=None):
    """Validate normalized inspect fields; no discovery-by-name or Docker invocation."""
    require(service in {"primary", "recovery"}, "unknown_service")
    expected = labels(service) | {"com.docker.compose.service": service}
    require(observation.get("name") == f"{PROJECT}-{service}-1", "wrong_container_name")
    require(
        all(observation.get("labels", {}).get(k) == v for k, v in expected.items()),
        "incorrect_container_labels",
    )
    require(
        type(observation.get("id")) is str and re.fullmatch(r"[0-9a-f]{64}", observation["id"]),
        "invalid_container_id",
    )
    require(observation.get("image") == IMAGE, "unapproved_image")
    require(observation.get("privileged") is False, "privileged_container")
    require(observation.get("network") == f"{PROJECT}_lab", "wrong_network")
    port = PORTS[service]
    require(observation.get("ports") == {"5432/tcp": [("127.0.0.1", port)]}, "unsafe_ports")
    expected_state = state or ("running" if service == "primary" else "exited")
    require(observation.get("state") == expected_state, "unexpected_container_state")
    data = "primary_data" if service == "primary" else "recovery_data"
    ro = service == "recovery"
    expected_mounts = [
        ("volume", f"{PROJECT}_{data}", "/var/lib/postgresql", True),
        ("volume", f"{PROJECT}_repository", REPOSITORY, not ro),
        ("volume", f"{PROJECT}_wal_archive", REPOSITORY + "/archive", not ro),
    ]
    # Configuration and SQL are baked into the image: every host bind, including the Docker
    # socket, is rejected. Docker does not guarantee mount order; compare as a multiset so
    # duplicates still fail.
    mounts = observation.get("mounts")
    require(
        isinstance(mounts, list)
        and all(isinstance(m, tuple) and len(m) == 4 for m in mounts)
        and sorted(mounts, key=repr) == sorted(expected_mounts, key=repr),
        "unapproved_mounts",
    )


def validate_volume(observation, logical, role):
    require(VOLUMES.get(logical) == role, "unknown_volume")
    require(observation.get("name") == f"{PROJECT}_{logical}", "wrong_volume_name")
    expected = labels(role) | {"com.docker.compose.volume": logical}
    require(
        all(observation.get("labels", {}).get(k) == v for k, v in expected.items()),
        "incorrect_volume_labels",
    )
    require(observation.get("driver") == "local", "unapproved_volume_driver")
    require(observation.get("options") == {}, "unapproved_volume_options")


def validate_disposable_volume(observation, logical):
    """Only restore destinations and repository copies may ever be removed."""
    require(logical in DISPOSABLE_VOLUMES, "protected_volume")
    validate_volume(observation, logical, VOLUMES[logical])


def validate_fresh_inventory(containers, volumes, networks):
    """Before any future creation, reserved identities must be absent, even when stopped."""
    for resources in (containers, volumes, networks):
        for item in resources:
            require(
                not item.get("name", "").lstrip("/").startswith(PROJECT)
                and item.get("labels", {}).get("com.docker.compose.project") != PROJECT,
                "phase3_resource_already_exists",
            )


def validate_storage(*, free_bytes, required_bytes):
    require(
        type(free_bytes) is int
        and type(required_bytes) is int
        and required_bytes > 0
        and free_bytes >= required_bytes,
        "insufficient_storage",
    )


def validate_wal_path(path):
    value = PurePosixPath(path)
    require(
        not value.is_absolute()
        and value.parts == ("pg_wal", value.name)
        and re.fullmatch(r"[0-9A-F]{24}(?:\.partial)?|[0-9A-F]{8}\.history", value.name),
        "unapproved_wal_path",
    )
