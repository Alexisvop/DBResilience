"""Read-only, credential-free evidence of the verified Phase 1 runtime."""

import json

from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.safety import assert_container

config = Config.load()
container = assert_container(config)
with connect(config, admin=True) as conn:
    version = conn.execute("SELECT version() AS version").fetchone()
    settings = conn.execute(
        "SELECT name, setting FROM pg_settings WHERE name IN "
        "('data_directory','server_version','server_version_num','fsync',"
        "'synchronous_commit','full_page_writes','password_encryption') ORDER BY name"
    ).fetchall()
    roles = conn.execute(
        "SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolreplication, "
        "rolbypassrls FROM pg_roles WHERE rolname LIKE 'dbresilience_%' ORDER BY rolname"
    ).fetchall()
    authentication = conn.execute(
        "SELECT type, database, user_name, address, auth_method "
        "FROM pg_hba_file_rules ORDER BY rule_number"
    ).fetchall()
with connect(config) as conn:
    app = conn.execute("SELECT current_user, current_database()").fetchone()
    transfer = conn.execute("SELECT * FROM transfers ORDER BY transfer_id").fetchall()
print(
    json.dumps(
        {
            "container": container,
            **version,
            "settings": settings,
            "roles": roles,
            "authentication": authentication,
            "application_connection": app,
            "application_transfers": transfer,
            "integrity": verify(config),
        },
        default=str,
        sort_keys=True,
        indent=2,
    )
)
