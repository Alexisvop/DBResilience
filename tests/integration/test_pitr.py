"""Read-only checks of the real `dbresilience_pitr` lab. Opt in with DBR_PITR=1.

The destructive experiments run only through `scripts/run_pitr.py` with operator
confirmation; this test never mutates Docker or the databases.
"""

import json
import os

import pytest

from dbresilience import pitr

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def status():
    if os.environ.get("DBR_PITR") != "1":
        pytest.skip("Set DBR_PITR=1 to inspect the PITR lab (read-only).")
    run = pitr.Run("status", execute=False)
    return pitr.cmd_status(run, None)


def test_protected_volumes_exist_and_pass_label_checks(status):
    for name in ("primary_data", "repository", "wal_archive"):
        assert status["volumes"][name] is True
    run = pitr.Run("status", execute=False)
    pitr.guard_volumes(run, "primary_data", "repository", "wal_archive")


def test_running_primary_lists_the_verified_backup(status):
    primary = status[pitr.PRIMARY]
    if not primary or primary["state"] != "running":
        pytest.skip("Primary is stopped; start it with `run_pitr.py up` to check backups.")
    label = status["state"].get("backup", {}).get("label")
    assert label in status["backups"]
    json.dumps(status)  # serializable, as printed by the CLI
