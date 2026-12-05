"""A3 regressions kept after the controller retirement: native metadata and timelines."""

import json

import pytest

from dbresilience import backup
from dbresilience import backup_safety as safety
from dbresilience.recovery import RecoveryTarget


def test_native_repo_one_metadata_matches_command(metadata, identity):
    result = backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")
    assert result["database"]["repo-key"] == 1
    assert "--repo=1" in backup.backup_plan("info").argv


@pytest.mark.parametrize(
    "change",
    [
        "repo-two",
        "missing-repos",
        "missing-key",
        "string-key",
        "bool-key",
        "duplicate-key",
        "bad-list",
        "bad-row",
        "bad-status",
        "unhealthy",
        "missing-backup-key",
        "missing-db-key",
        "inconsistent",
        "missing-reference",
        "bool-db-id",
        "string-system-id",
        "wrong-stanza",
        "wrong-cluster",
        "incomplete",
    ],
)
def test_repository_schema_and_references_fail_closed(metadata, identity, change):
    stanza = metadata[0]
    item = stanza["backup"][0]
    if change == "repo-two":
        stanza["repo"][0]["key"] = 2
        stanza["db"][0]["repo-key"] = item["database"]["repo-key"] = 2
    elif change == "missing-repos":
        del stanza["repo"]
    elif change == "missing-key":
        del stanza["repo"][0]["key"]
    elif change in {"string-key", "bool-key"}:
        stanza["repo"][0]["key"] = "1" if change == "string-key" else True
    elif change == "duplicate-key":
        stanza["repo"].append(stanza["repo"][0].copy())
    elif change == "bad-list":
        stanza["repo"] = {"key": 1}
    elif change == "bad-row":
        stanza["repo"] = [None]
    elif change == "bad-status":
        stanza["repo"][0]["status"]["code"] = False
    elif change == "unhealthy":
        stanza["repo"][0]["status"]["code"] = 1
    elif change == "missing-backup-key":
        del item["database"]["repo-key"]
    elif change == "missing-db-key":
        del stanza["db"][0]["repo-key"]
    elif change == "inconsistent":
        item["database"]["repo-key"] = 2
    elif change == "missing-reference":
        stanza["db"][0]["id"] = 2
    elif change == "bool-db-id":
        item["database"]["id"] = True
    elif change == "string-system-id":
        stanza["db"][0]["system-id"] = identity.cluster_id
    elif change == "wrong-stanza":
        stanza["name"] = "other"
    elif change == "wrong-cluster":
        stanza["db"][0]["system-id"] += 1
    else:
        item["timestamp"]["stop"] = None
    with pytest.raises(safety.BackupSafetyError):
        backup.validate_backup_info(json.dumps(metadata), identity, "20261026-120000F")


@pytest.mark.parametrize("timeline", [0, 1, 4294967295, 4294967296, -1, True, False, None, "1"])
def test_timeline_range_and_exact_integer_type(timeline):
    target = RecoveryTarget("name", "phase3_target", timeline)
    if type(timeline) is int and 1 <= timeline <= 4294967295:
        assert f"--target-timeline={timeline}" in target.options()
    else:
        with pytest.raises(safety.BackupSafetyError, match="explicit_timeline_required"):
            target.options()
