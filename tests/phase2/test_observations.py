"""Non-SIGKILL scenarios; explicit Phase 2 identity and opt-in, never protected lab fixtures."""

import os
from pathlib import Path

import pytest

from dbresilience.config import Config
from dbresilience.experiments import run_scenario

pytestmark = pytest.mark.skipif(
    os.environ.get("DBR_PHASE2_TESTS") != "1", reason="Requires isolated Phase 2 experiment opt-in"
)


@pytest.mark.parametrize("scenario", ["WAL-01", "CR-01", "CR-03"])
def test_observation_and_client_scenarios(scenario):
    run_scenario(
        Config.load(Path(os.environ["DBR_ENV_FILE"])), scenario, Path("docs/evidence/phase2/runs")
    )
