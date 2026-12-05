"""Connections are restricted to loopback and the authenticated lab marker."""

import psycopg
from psycopg.rows import dict_row

from dbresilience.config import Config, ConfigurationError


def assert_lab(conn, config: Config):
    if config.database not in {"dbresilience", "dbresilience_test"}:
        raise ConfigurationError("Unexpected database destination.")
    row = conn.execute(
        "SELECT project, phase, token, database_name, current_database() AS actual "
        "FROM lab.lab_metadata WHERE singleton"
    ).fetchone()
    if not row or (
        row["project"],
        row["phase"],
        row["token"],
        row["database_name"],
        row["actual"],
    ) != (config.project, config.phase, config.token, config.database, config.database):
        raise ConfigurationError("Destination is not the expected lab phase and identity.")


def connect(config: Config, *, admin: bool = False):
    # Phase 1 uses its original connector. Only an explicit Phase 2 operation has a budget.
    from dbresilience.execution import current_deadline, deadline_connect

    connector = (
        deadline_connect
        if config.phase == 2 and current_deadline() is not None
        else psycopg.connect
    )
    try:
        conn = connector(
            host="127.0.0.1",
            hostaddr="127.0.0.1",
            port=config.port,
            dbname=config.database,
            user="dbresilience_admin" if admin else "dbresilience_app",
            password=config.admin_password if admin else config.app_password,
            connect_timeout=5,
            autocommit=True,
            row_factory=dict_row,
            options=(
                "-c search_path=lab,pg_catalog -c statement_timeout=15000 -c lock_timeout=10000"
            ),
            application_name=f"dbresilience_phase{config.phase}",
        )
    except psycopg.Error:
        # Driver traceback arguments can include a password-bearing conninfo string.
        raise psycopg.OperationalError("Cannot connect to the configured local lab.") from None
    try:
        assert_lab(conn, config)
    except Exception:
        conn.close()
        raise
    return conn


def seed(config: Config):
    with connect(config) as conn:
        return conn.execute("SELECT lab.seed_accounts() AS inserted").fetchone()
