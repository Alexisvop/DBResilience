"""Restore contracts and measurement arithmetic; no real backup/recovery evidence."""

import json

import pytest
from test_phase3_safety import container, volume

from dbresilience import recovery
from dbresilience.backup_safety import RECOVERY_DATA, BackupSafetyError


@pytest.fixture
def facts(metadata, identity):
    # Synthetic observations; the controller gathers real ones immediately before restore.
    return {
        "target_pgdata": RECOVERY_DATA,
        "target_container_exists": False,
        "destination_empty": True,
        "primary": container(),
        "volume": volume(),
        "repository_volume": volume("repository", "repository"),
        "archive_volume": volume("wal_archive", "archive"),
        "cluster_id": identity.cluster_id,
        "stanza": "pitr",
        "postgres_major": 18,
        "free_bytes": 100,
        "required_bytes": 50,
        "backup_info": json.dumps(metadata),
        "backup_verified": True,
        "required_wal_verified": True,
        "target_after_backup": True,
    }


def test_restore_plan_requires_explicit_backup_and_distinct_destination(identity, facts):
    plan = recovery.prepare_restore(
        identity,
        recovery.RecoveryTarget("name", "phase3_before_delete", 1),
        "20261026-120000F",
        facts,
    )
    assert f"--pg1-path={RECOVERY_DATA}" in plan.argv
    assert "--no-delta" in plan.argv and "--target-action=pause" in plan.argv
    assert "--set=20261026-120000F" in plan.argv and plan.service == "recovery"
    assert plan.argv[1] == "--config=/etc/pgbackrest/recovery.conf"
    assert plan.argv[-1] == "restore" and "--type=name" in plan.argv


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("target_pgdata", "/var/lib/postgresql/18/docker", "unapproved_restore_path"),
        ("target_container_exists", True, "existing_target_container"),
        ("target_container_exists", None, "existing_target_container"),
        ("destination_empty", False, "nonempty_destination"),
        ("destination_empty", None, "nonempty_destination"),
        ("cluster_id", "7700426461194825772", "incorrect_cluster_identity"),
        ("stanza", "main", "wrong_stanza"),
        ("postgres_major", 17, "wrong_major"),
        ("free_bytes", 0, "insufficient_storage"),
        ("backup_verified", False, "backup_verification_required"),
        ("required_wal_verified", False, "required_wal_missing_or_unverified"),
        ("target_after_backup", False, "target_must_follow_backup"),
    ],
)
def test_restore_refusals(identity, facts, field, value, code):
    facts[field] = value
    with pytest.raises(BackupSafetyError, match=code):
        recovery.prepare_restore(
            identity, recovery.RecoveryTarget("name", "phase3_target", 1), "20261026-120000F", facts
        )


def test_unknown_target_rejected_before_filesystem_or_resource_access(identity):
    with pytest.raises(BackupSafetyError, match="invalid_restore_target"):
        recovery.prepare_restore(
            identity, recovery.RecoveryTarget("arbitrary", "x", 1), "20261026-120000F", None
        )


@pytest.mark.parametrize(
    "kind,value,timeline,exclusive",
    [
        ("name", "phase3_target", 1, True),
        ("name", "../target", 1, False),
        ("name", "phase3_x; true", 1, False),
        ("time", "2026-10-26 12:00:00", 1, False),
        ("time", "2026-02-30T12:00:00Z", 1, False),
        ("lsn", "bad", 1, False),
        ("immediate", "latest", 1, False),
        ("immediate", "consistent", 1, True),
        ("name", "phase3_target", 0, False),
        ("name", "phase3_target", True, False),
        ("name", "phase3_target", 1, "true"),
    ],
)
def test_invalid_target_semantics(kind, value, timeline, exclusive):
    with pytest.raises(BackupSafetyError):
        recovery.RecoveryTarget(kind, value, timeline, exclusive).options()


@pytest.mark.parametrize(
    "kind,value,exclusive",
    [
        ("name", "phase3_target", False),
        ("time", "2026-10-26T12:30:00Z", True),
        ("lsn", "0/123ABC", True),
        ("immediate", "consistent", False),
    ],
)
def test_supported_target_semantics(kind, value, exclusive):
    options = recovery.RecoveryTarget(kind, value, 1, exclusive).options()
    assert ("--target-exclusive" in options) is exclusive
    assert (f"--target={value}" in options) is (kind != "immediate")
    # pgBackRest 2.60 rejects --target-timeline with --type=immediate (error 031).
    assert ("--target-timeline=1" in options) is (kind != "immediate")
    assert options[0] == f"--type={kind}" and "--target-action=pause" in options


def test_time_target_before_backup_is_rejected(identity, facts):
    with pytest.raises(BackupSafetyError, match="target_must_follow_backup"):
        recovery.prepare_restore(
            identity,
            recovery.RecoveryTarget("time", "2020-01-01T00:00:00Z", 1),
            "20261026-120000F",
            facts,
        )


U1 = "11111111-1111-4111-8111-111111111111"
U2 = "22222222-2222-4222-8222-222222222222"
U3 = "33333333-3333-4333-8333-333333333333"


def test_intentional_pitr_excludes_acknowledged_work():
    result = recovery.observed_rpo(
        {U1: "2026-10-26T12:00:00Z", U2: "2026-10-26T12:00:03Z"}, [U1], uncertain=[U3]
    )
    assert result["included_uuids"] == [U1] and result["excluded_uuids"] == [U2]
    assert result["excluded_acknowledged_count"] == 1 and result["ack_window_seconds"] == 3
    assert result["uncertain_uuids"] == [U3]


def test_no_recovered_ack_does_not_imply_zero_time_rpo():
    result = recovery.observed_rpo({U1: "2026-10-26T12:00:00Z"}, [])
    assert result["ack_window_seconds"] is None and result["excluded_acknowledged_count"] == 1


@pytest.mark.parametrize(
    "ack,recovered,uncertain",
    [
        ({"bad": "2026-10-26T12:00:00Z"}, [], []),
        ({U1: "2026-10-26T12:00:00"}, [], []),
        ({U1: "invalidZ"}, [], []),
        ({U1: "2026-10-26T12:00:00Z"}, [], [U1]),
    ],
)
def test_invalid_rpo_observations(ack, recovered, uncertain):
    with pytest.raises(BackupSafetyError):
        recovery.observed_rpo(ack, recovered, uncertain=uncertain)


def test_rto_starts_at_decision_and_requires_validation():
    events = {
        "decision": 10,
        "restore_started": 12,
        "restore_finished": 20,
        "startup_finished": 23,
        "validated": 25,
    }
    assert recovery.observed_rto(events, integrity_validated=True) == {
        "decision_to_restore_seconds": 2,
        "restore_seconds": 8,
        "startup_seconds": 3,
        "validation_seconds": 2,
        "total_rto_seconds": 15,
    }
    with pytest.raises(BackupSafetyError, match="readiness_and_integrity_required"):
        recovery.observed_rto(events, integrity_validated=False)


@pytest.mark.parametrize("value", [None, -1, float("nan"), float("inf"), True, 9])
def test_invalid_rto_events(value):
    events = {
        "decision": 10,
        "restore_started": 12,
        "restore_finished": 20,
        "startup_finished": 23,
        "validated": value,
    }
    with pytest.raises(BackupSafetyError):
        recovery.observed_rto(events, integrity_validated=True)
