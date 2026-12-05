"""Never enabled by ordinary pytest; opt-in must name the exact approved target."""

import os
from pathlib import Path

import pytest

from dbresilience.config import Config
from dbresilience.experiments import run_scenario

pytestmark = [
    pytest.mark.crash,
    pytest.mark.skipif(
        os.environ.get("DBR_CRASH_TESTS") != "1",
        reason="SIGKILL requires explicit authorization and DBR_CRASH_TESTS=1",
    ),
]


@pytest.mark.parametrize("scenario", ["CR-02", "CR-LOAD"])
@pytest.mark.parametrize("repeat", [1, 2])
def test_authorized_recovery(scenario, repeat):
    # No data fixture is requested before the collection-time skip marker.
    config = Config.load(Path(os.environ["DBR_ENV_FILE"]))
    run_scenario(
        config,
        scenario,
        Path("docs/evidence/phase2/runs"),
        execute=True,
        container=os.environ["DBR_CRASH_CONTAINER_ID"],
        cluster=os.environ["DBR_CRASH_CLUSTER_ID"],
    )
