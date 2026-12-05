import os

import pytest

from dbresilience.config import Config, ConfigurationError
from dbresilience.database import connect, seed
from dbresilience.safety import assert_container


@pytest.fixture(scope="session")
def lab_config():
    if os.environ.get("DBR_INTEGRATION") != "1":
        pytest.skip("Set DBR_INTEGRATION=1 to opt into guarded lab integration tests.")
    config = Config.load(test=True)
    assert_container(config)
    with connect(config) as conn:
        if (conn.info.dbname, conn.info.user, conn.info.hostaddr, conn.info.port) != (
            "dbresilience_test",
            "dbresilience_app",
            "127.0.0.1",
            config.port,
        ):
            raise ConfigurationError("Unexpected integration database, role or endpoint.")
    return config


@pytest.fixture
def db(lab_config):
    # Verify Docker and authenticated database identity before every reset.
    assert_container(lab_config)
    if lab_config.database != "dbresilience_test":
        raise ConfigurationError("Refusing reset outside the isolated test database.")
    with connect(lab_config, admin=True) as conn, conn.transaction():
        if (conn.info.dbname, conn.info.user) != ("dbresilience_test", "dbresilience_admin"):
            raise ConfigurationError("Unexpected test reset role or database.")
        conn.execute("TRUNCATE lab.ledger_entries, lab.transfers, lab.accounts")
    seed(lab_config)
    return lab_config
