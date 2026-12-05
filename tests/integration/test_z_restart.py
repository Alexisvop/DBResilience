import hashlib
import json
import os
import subprocess

import pytest
from test_transactions import KEY, snapshot

from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.safety import ROOT, assert_container, compose_command
from dbresilience.transfers import transfer

pytestmark = [
    pytest.mark.integration,
    pytest.mark.restart,
    pytest.mark.skipif(
        os.environ.get("DBR_RESTART") != "1",
        reason="Set DBR_RESTART=1 to authorize normal stop/start of the verified lab.",
    ),
]


def test_normal_shutdown_restart_preserves_all_data(db):
    container = assert_container(db)
    compose = compose_command(db)
    transfer(db, 1, 2, 4321, KEY)
    before = snapshot(db)
    with connect(db, admin=True) as conn:
        cluster_before = conn.execute(
            "SELECT system_identifier FROM pg_control_system()"
        ).fetchone()
    # Unlimited graceful shutdown timeout prevents escalation to forced termination.
    subprocess.run([*compose, "stop", "--timeout", "-1", "postgres"], cwd=ROOT, check=True)
    assert assert_container(db) == container
    subprocess.run(
        [*compose, "up", "--detach", "--no-recreate", "--wait", "--wait-timeout", "90", "postgres"],
        cwd=ROOT,
        check=True,
    )
    assert assert_container(db) == container
    after = snapshot(db)
    with connect(db, admin=True) as conn:
        cluster_after = conn.execute("SELECT system_identifier FROM pg_control_system()").fetchone()
    assert before == after and cluster_before == cluster_after
    assert verify(db)["ok"]
    digest = hashlib.sha256(json.dumps(before, default=str, sort_keys=True).encode()).hexdigest()
    print(
        f"RESTART: full account/transfer/ledger snapshots identical; sha256={digest}; "
        f"cluster={cluster_after['system_identifier']}; same container and persistent volume"
    )
