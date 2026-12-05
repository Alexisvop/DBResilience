"""Read-only PostgreSQL 18 WAL and checkpoint observations, not per-transfer costs."""

from datetime import UTC, datetime

from dbresilience.crash_safety import require, verify_target
from dbresilience.database import connect
from dbresilience.execution import bounded

SETTINGS = (
    "fsync",
    "synchronous_commit",
    "full_page_writes",
    "wal_level",
    "wal_sync_method",
    "wal_compression",
    "wal_buffers",
    "wal_segment_size",
    "checkpoint_timeout",
    "checkpoint_completion_target",
    "checkpoint_flush_after",
    "checkpoint_warning",
    "max_wal_size",
    "min_wal_size",
    "data_checksums",
    "log_checkpoints",
)


@bounded(60)
def inspect_wal(config):
    target = verify_target(config)
    with connect(config, admin=True) as conn, conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        server = conn.execute(
            "SELECT version() AS postgres_version, "
            "current_setting('server_version_num')::int AS version_number, "
            "pg_is_in_recovery() AS in_recovery, pg_postmaster_start_time() AS started_at"
        ).fetchone()
        require(
            180000 <= server["version_number"] < 190000 and not server["in_recovery"],
            "Inspection requires the verified PostgreSQL 18 primary.",
        )
        positions = conn.execute(
            "SELECT pg_current_wal_lsn()::text AS write_lsn, "
            "pg_current_wal_insert_lsn()::text AS insert_lsn, "
            "pg_current_wal_flush_lsn()::text AS flush_lsn"
        ).fetchone()
        segment = conn.execute(
            "SELECT * FROM pg_walfile_name_offset(%s::pg_lsn)", (positions["write_lsn"],)
        ).fetchone()
        settings = conn.execute(
            "SELECT name, setting, unit, source, pending_restart FROM pg_settings "
            "WHERE name = ANY(%s) ORDER BY name",
            (list(SETTINGS),),
        ).fetchall()
        require({r["name"] for r in settings} == set(SETTINGS), "Missing required WAL settings.")
        return {
            "observed_at_utc": datetime.now(UTC).isoformat(),
            "target": target,
            "server": server,
            "positions": positions,
            "segment": segment,
            "settings": settings,
            "pg_stat_wal": conn.execute("SELECT * FROM pg_stat_wal").fetchone(),
            "pg_stat_checkpointer": conn.execute("SELECT * FROM pg_stat_checkpointer").fetchone(),
            "pg_control_checkpoint": conn.execute(
                "SELECT * FROM pg_control_checkpoint()"
            ).fetchone(),
            "pg_control_recovery": conn.execute("SELECT * FROM pg_control_recovery()").fetchone(),
            "limitations": [
                "Cluster-wide counters may lag; no statistics reset or forced checkpoint.",
                "LSN samples are successive observations, not an atomic WAL snapshot.",
                "Background writes prevent exact per-transfer WAL attribution.",
            ],
        }


def lsn_number(value):
    high, low = value.split("/")
    return (int(high, 16) << 32) + int(low, 16)
