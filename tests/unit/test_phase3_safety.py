"""Fail-closed Phase 3 identity, container and volume guards with synthetic observations."""

from dataclasses import replace

import pytest

from dbresilience import backup_safety as safety


def identity():
    return safety.Identity(safety.PROJECT, safety.STANZA, "8888888888888888888")


def container(service="primary"):
    recovery = service == "recovery"
    data = "recovery_data" if recovery else "primary_data"
    observed = {
        "name": f"{safety.PROJECT}-{service}-1",
        "id": "a" * 64,
        "image": safety.IMAGE,
        "labels": safety.labels(service) | {"com.docker.compose.service": service},
        "privileged": False,
        "network": f"{safety.PROJECT}_lab",
        "state": "exited" if recovery else "running",
        "ports": {"5432/tcp": [("127.0.0.1", safety.PORTS[service])]},
        "mounts": [
            ("volume", f"{safety.PROJECT}_{data}", "/var/lib/postgresql", True),
            ("volume", f"{safety.PROJECT}_repository", safety.REPOSITORY, not recovery),
            (
                "volume",
                f"{safety.PROJECT}_wal_archive",
                safety.REPOSITORY + "/archive",
                not recovery,
            ),
        ],
    }
    return observed


def volume(logical="recovery_data", role="recovery"):
    return {
        "name": f"{safety.PROJECT}_{logical}",
        "driver": "local",
        "options": {},
        "labels": safety.labels(role) | {"com.docker.compose.volume": logical},
    }


@pytest.mark.parametrize(
    "field,value",
    [
        ("project", "dbresilience_lab"),
        ("stanza", "main"),
        ("postgres_major", 17),
        ("postgres_major", True),
        ("cluster_id", "7700426461194825772"),
        ("cluster_id", "7700042295218901035"),
        ("cluster_id", "7700126836146188331"),
        ("cluster_id", "unknown"),
        ("pgbackrest_version", "2.55.0"),
        ("pgbackrest_version", "2.60.1"),
    ],
)
def test_identity_refusal(field, value):
    with pytest.raises(safety.BackupSafetyError):
        replace(identity(), **{field: value}).validate()


def test_valid_identity_and_resource_contracts():
    identity().validate()
    safety.validate_container(container(), "primary")
    safety.validate_container(container("recovery"), "recovery")
    safety.validate_volume(volume(), "recovery_data", "recovery")
    safety.validate_fresh_inventory([], [], [])


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "dbresilience_lab-postgres-1"),
        ("labels", {}),
        ("id", "a" * 12),
        ("image", "postgres:18"),
        ("privileged", True),
        ("network", "bridge"),
        ("state", "running"),
        ("ports", {"5432/tcp": [("0.0.0.0", 55436)]}),
        ("mounts", [("bind", "/tmp", "/var/lib/postgresql", True)]),
    ],
)
def test_incorrect_target_container_fields(field, value):
    observed = container("recovery")
    observed[field] = value
    with pytest.raises(safety.BackupSafetyError):
        safety.validate_container(observed, "recovery")


def test_unknown_service_rejected_before_observation_access():
    with pytest.raises(safety.BackupSafetyError, match="unknown_service"):
        safety.validate_container(None, "production")


@pytest.mark.parametrize("change", ["socket", "rw_repo", "primary_volume", "bind"])
def test_extra_or_unsafe_recovery_mount(change):
    observed = container("recovery")
    if change == "socket":
        observed["mounts"].append(("bind", "/var/run/docker.sock", "/var/run/docker.sock", True))
    elif change == "rw_repo":
        observed["mounts"][1] = ("volume", f"{safety.PROJECT}_repository", safety.REPOSITORY, True)
    elif change == "primary_volume":
        observed["mounts"][0] = (
            "volume",
            f"{safety.PROJECT}_primary_data",
            "/var/lib/postgresql",
            True,
        )
    else:
        observed["mounts"].append(("bind", "/etc", "/host", False))
    with pytest.raises(safety.BackupSafetyError, match="unapproved_mounts"):
        safety.validate_container(observed, "recovery")


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "dbresilience_lab_pgdata"),
        ("labels", {}),
        ("driver", "nfs"),
        ("options", {"device": "/etc"}),
    ],
)
def test_volume_substitution(field, value):
    observed = volume()
    observed[field] = value
    with pytest.raises(safety.BackupSafetyError):
        safety.validate_volume(observed, "recovery_data", "recovery")


@pytest.mark.parametrize("resource", [0, 1, 2])
@pytest.mark.parametrize("match", ["name", "label"])
def test_existing_resources_never_replaced(resource, match):
    inventory = [[], [], []]
    observed = {"name": f"{safety.PROJECT}_recovery_data", "labels": {}}
    if match == "label":
        observed = {"name": "renamed", "labels": {"com.docker.compose.project": safety.PROJECT}}
    inventory[resource].append(observed)
    with pytest.raises(safety.BackupSafetyError, match="phase3_resource_already_exists"):
        safety.validate_fresh_inventory(*inventory)


@pytest.mark.parametrize("free,required", [(1, 2), (0, 1), (-1, 1), (True, 1), (3, 0), (3, "2")])
def test_insufficient_or_invalid_storage(free, required):
    with pytest.raises(safety.BackupSafetyError, match="insufficient_storage"):
        safety.validate_storage(free_bytes=free, required_bytes=required)


def test_storage_boundary():
    safety.validate_storage(free_bytes=2, required_bytes=2)


def test_mount_order_is_irrelevant_but_duplicates_and_shapes_still_fail():
    observed = container()
    observed["mounts"].reverse()
    safety.validate_container(observed, "primary")
    duplicated = container()
    duplicated["mounts"].append(duplicated["mounts"][0])
    for bad in (duplicated["mounts"], None, "mounts", [["volume", "x", "/y", True]]):
        observed = container()
        observed["mounts"] = bad
        with pytest.raises(safety.BackupSafetyError, match="unapproved_mounts"):
            safety.validate_container(observed, "primary")


@pytest.mark.parametrize("logical", ["recovery_data", "pitr02_repository", "pitr02_wal_archive"])
def test_only_restore_targets_and_repository_copies_are_disposable(logical):
    role = safety.VOLUMES[logical]
    safety.validate_disposable_volume(volume(logical, role), logical)


@pytest.mark.parametrize("logical", ["primary_data", "repository", "wal_archive", "other"])
def test_primary_repository_and_archive_can_never_be_removed(logical):
    role = safety.VOLUMES.get(logical, "primary")
    with pytest.raises(safety.BackupSafetyError, match="protected_volume"):
        safety.validate_disposable_volume(volume(logical, role), logical)


def test_disposable_volume_still_requires_its_labels():
    observed = volume("recovery_data", "recovery")
    observed["labels"]["com.docker.compose.project"] = "dbresilience_lab"
    with pytest.raises(safety.BackupSafetyError, match="incorrect_volume_labels"):
        safety.validate_disposable_volume(observed, "recovery_data")


def test_running_recovery_requires_explicit_state():
    observed = container("recovery")
    observed["state"] = "running"
    with pytest.raises(safety.BackupSafetyError, match="unexpected_container_state"):
        safety.validate_container(observed, "recovery")
    safety.validate_container(observed, "recovery", state="running")
