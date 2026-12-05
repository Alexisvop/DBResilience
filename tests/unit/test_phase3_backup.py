"""Safe pgBackRest planning/diagnostic regressions, without live pgBackRest or Docker."""

import json
import subprocess
from pathlib import Path

import pytest

from dbresilience import backup
from dbresilience.backup_safety import BackupSafetyError, validate_wal_path

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("operation", ["stanza-create", "check", "full", "info", "verify"])
def test_command_plans(operation):
    plan = backup.backup_plan(
        operation, backup_label="20261026-120000F" if operation == "verify" else None
    )
    assert plan.status == "NOT VERIFIED" and plan.service == "primary"
    assert plan.changes_state == (operation in {"stanza-create", "check", "full"})
    assert plan.argv[:3] == ("pgbackrest", f"--config={backup.CONFIG}", "--stanza=pitr")
    # pgBackRest 2.60 rejects --repo for stanza-create and check.
    assert ("--repo=1" in plan.argv) == (operation not in {"stanza-create", "check"})


@pytest.mark.parametrize("operation", ["restore", "expire", "stanza-delete", "stop", "", "FULL"])
def test_unapproved_backup_operations(operation):
    with pytest.raises(BackupSafetyError, match="unknown_backup_operation"):
        backup.backup_plan(operation)


def test_no_automatic_expiration_or_implicit_backup_selection():
    assert "--no-expire-auto" in backup.backup_plan("full").argv
    with pytest.raises(BackupSafetyError, match="invalid_full_backup_label"):
        backup.backup_plan("verify")
    with pytest.raises(BackupSafetyError, match="unexpected_backup_label"):
        backup.backup_plan("info", backup_label="20261026-120000F")


def test_native_backup_info_shape(metadata, identity):
    result = backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")
    assert result["archive"]["stop"] == "000000010000000000000002"


@pytest.mark.parametrize("raw", ["not JSON", "null", "[]", "{}", "[{}]", "[null]", "[1]"])
def test_corrupt_metadata(raw, identity):
    with pytest.raises(BackupSafetyError):
        backup.validate_backup_info(raw, identity, "20261026-120000F")


@pytest.mark.parametrize(
    "field,value",
    [
        ("type", "incr"),
        ("error", True),
        ("error", 1),
        ("error", "false"),
        ("timestamp", {"start": 1, "stop": None}),
        ("archive", {"start": "000000010000000000000001", "stop": None}),
        ("label", "20261026-000000F"),
        ("database", {"id": 2, "repo-key": 1}),
    ],
)
def test_incomplete_backup(field, value, metadata, identity):
    metadata[0]["backup"][0][field] = value
    with pytest.raises(BackupSafetyError):
        backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")


@pytest.mark.parametrize("change", ["cluster", "major", "stanza", "unavailable"])
def test_repository_metadata_identity(change, metadata, identity):
    if change == "cluster":
        metadata[0]["db"][0]["system-id"] = 9999999999999999999
    elif change == "major":
        metadata[0]["db"][0]["version"] = "17"
    elif change == "stanza":
        metadata[0]["name"] = "other"
    else:
        metadata[0]["status"]["code"] = 1
    with pytest.raises(BackupSafetyError):
        backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")


def test_boolean_is_not_a_native_repository_status_code(metadata, identity):
    metadata[0]["status"]["code"] = False
    with pytest.raises(BackupSafetyError, match="repository_not_healthy"):
        backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")


def test_reversed_wal_range_is_not_a_complete_backup(metadata, identity):
    metadata[0]["backup"][0]["archive"]["stop"] = "000000010000000000000000"
    with pytest.raises(BackupSafetyError, match="invalid_backup_wal_range"):
        backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")


@pytest.mark.parametrize("code", [1, 28, 72, 103])
def test_real_archive_shell_propagates_failure_with_fake_binary(tmp_path, code):
    config = (ROOT / "infra/pgbackrest/postgresql.conf").read_text()
    command = next(line for line in config.splitlines() if line.startswith("archive_command"))
    command = command.split(" = ", 1)[1].strip("'")
    fake = tmp_path / "pgbackrest"
    fake.write_text(f"#!/bin/sh\nexit {code}\n")
    fake.chmod(0o700)
    result = subprocess.run(
        ["/bin/sh", "-c", command.replace("%p", "pg_wal/" + "A" * 24)],
        env={"PATH": str(tmp_path)},
        capture_output=True,
        check=False,
        timeout=2,
    )
    assert result.returncode == code


@pytest.mark.parametrize(
    "wal",
    [
        "/etc/passwd",
        "../pg_wal/" + "A" * 24,
        "pg_wal/../" + "A" * 24,
        "pg_wal/abc;true",
        "pg_wal/a",
    ],
)
def test_archive_rejects_unsafe_wal(wal):
    with pytest.raises(BackupSafetyError, match="unapproved_wal_path"):
        validate_wal_path(wal)


@pytest.mark.parametrize("available,code", [(False, 0), (True, 1), (True, 28), (True, None)])
def test_archive_health_fails_closed(available, code):
    with pytest.raises(BackupSafetyError):
        backup.archive_health({}, repository_available=available, archive_exit_code=code)


def test_archiver_retains_failures_without_claiming_continuity():
    result = backup.archive_health(
        {"archived_count": 2, "failed_count": 3, "last_archived_wal": "A" * 24},
        repository_available=True,
        archive_exit_code=0,
    )
    assert result["failed_count"] == 3 and result["continuity"] == "NOT VERIFIED"
    with pytest.raises(BackupSafetyError, match="archive_not_observed"):
        backup.archive_health(
            {"archived_count": 0, "failed_count": 0}, repository_available=True, archive_exit_code=0
        )
