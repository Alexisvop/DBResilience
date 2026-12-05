"""pgBackRest command plans and native metadata validation."""

import json
from dataclasses import dataclass

from dbresilience.backup_safety import (
    STANZA,
    BackupSafetyError,
    Identity,
    require,
    validate_wal_path,
)

CONFIG = "/etc/pgbackrest/pgbackrest.conf"
REPO_NUMBER = 1


@dataclass(frozen=True)
class CommandPlan:
    operation: str
    service: str
    argv: tuple[str, ...]
    changes_state: bool
    status: str = "NOT VERIFIED"


def pgbackrest_args(*options, recovery=False, repo=True):
    """pgBackRest 2.60 rejects --repo for stanza-create and check (all repositories)."""
    config = "/etc/pgbackrest/recovery.conf" if recovery else CONFIG
    return (
        "pgbackrest",
        f"--config={config}",
        f"--stanza={STANZA}",
        *((f"--repo={REPO_NUMBER}",) if repo else ()),
        *options,
    )


def backup_plan(operation, *, backup_label=None):
    commands = {
        "stanza-create": ("primary", True, ("stanza-create",)),
        # check can switch WAL, so it is state-changing even though its name sounds read-only.
        "check": ("primary", True, ("check",)),
        "full": ("primary", True, ("--type=full", "--no-expire-auto", "backup")),
        "info": ("primary", False, ("--output=json", "info")),
        "verify": ("primary", False, ("--output=text", "verify")),
    }
    require(operation in commands, "unknown_backup_operation")
    service, changes, args = commands[operation]
    if operation == "verify":
        validate_backup_label(backup_label)
        args = (f"--set={backup_label}", *args)
    else:
        require(backup_label is None, "unexpected_backup_label")
    repo = operation not in {"stanza-create", "check"}
    return CommandPlan(operation, service, pgbackrest_args(*args, repo=repo), changes)


def validate_backup_label(label):
    import re

    require(
        type(label) is str and re.fullmatch(r"[0-9]{8}-[0-9]{6}F", label),
        "invalid_full_backup_label",
    )


def validate_backup_info(raw, identity: Identity, backup_label):
    """Validate native pgBackRest info JSON, not invented metadata as recovery proof."""
    identity.validate()
    validate_backup_label(backup_label)
    try:
        data = json.loads(raw)
        require(type(data) is list and len(data) == 1, "invalid_backup_metadata")
        stanza = data[0]
        require(type(stanza) is dict, "invalid_backup_metadata")
        require(stanza["name"] == identity.stanza, "wrong_stanza")
        require(
            type(stanza["status"]["code"]) is int and stanza["status"]["code"] == 0,
            "repository_not_healthy",
        )
        repositories = stanza["repo"]
        require(type(repositories) is list and bool(repositories), "invalid_repository_metadata")
        for repo in repositories:
            require(
                type(repo) is dict and type(repo.get("key")) is int and repo["key"] > 0,
                "invalid_repository_metadata",
            )
        repo_keys = {repo["key"] for repo in repositories}
        require(len(repo_keys) == len(repositories), "invalid_repository_metadata")
        selected = [repo for repo in repositories if repo["key"] == REPO_NUMBER]
        require(len(selected) == 1, "wrong_repository_number")
        require(
            type(selected[0]["status"]["code"]) is int and selected[0]["status"]["code"] == 0,
            "repository_not_healthy",
        )
        require(
            type(stanza["backup"]) is list and all(type(item) is dict for item in stanza["backup"]),
            "invalid_backup_metadata",
        )
        matches = [item for item in stanza["backup"] if item["label"] == backup_label]
        require(len(matches) == 1, "backup_missing_or_ambiguous")
        backup = matches[0]
        require(
            backup["type"] == "full" and ("error" not in backup or backup["error"] is False),
            "incomplete_backup",
        )
        start, stop = backup["timestamp"]["start"], backup["timestamp"]["stop"]
        require(type(start) is int and type(stop) is int and 0 < start <= stop, "incomplete_backup")
        reference = backup["database"]
        require(
            type(reference) is dict
            and type(reference.get("repo-key")) is int
            and reference["repo-key"] == REPO_NUMBER,
            "wrong_repository_number",
        )
        require(
            type(reference.get("id")) is int and reference["id"] > 0, "invalid_database_metadata"
        )
        require(type(stanza["db"]) is list, "invalid_database_metadata")
        for db in stanza["db"]:
            require(
                type(db) is dict
                and type(db.get("id")) is int
                and db["id"] > 0
                and type(db.get("repo-key")) is int
                and db["repo-key"] in repo_keys,
                "invalid_database_metadata",
            )
        dbs = [
            db
            for db in stanza["db"]
            if db["id"] == reference["id"] and db["repo-key"] == REPO_NUMBER
        ]
        require(
            len(dbs) == 1
            and type(dbs[0]["system-id"]) is int
            and str(dbs[0]["system-id"]) == identity.cluster_id,
            "incorrect_cluster_identity",
        )
        require(dbs[0]["version"] == "18", "wrong_major")
        for field in ("start", "stop"):
            wal = backup["archive"][field]
            validate_wal_path("pg_wal/" + wal)
            require(len(wal) == 24, "incomplete_backup")
        require(
            int(backup["archive"]["start"][:8], 16) > 0
            and backup["archive"]["start"] <= backup["archive"]["stop"]
            and backup["archive"]["start"][:8] == backup["archive"]["stop"][:8],
            "invalid_backup_wal_range",
        )
        return backup
    except (KeyError, TypeError, ValueError) as error:
        if isinstance(error, BackupSafetyError):
            raise
        raise BackupSafetyError("invalid_backup_metadata") from None


def archive_health(stats, *, repository_available, archive_exit_code):
    """Keep PostgreSQL's cumulative failure counter; min/max WAL is not continuity proof."""
    require(type(repository_available) is bool and repository_available, "archive_unavailable")
    require(type(archive_exit_code) is int and archive_exit_code == 0, "archive_command_failed")
    try:
        require(
            type(stats["failed_count"]) is int and stats["failed_count"] >= 0,
            "invalid_archiver_observation",
        )
        require(
            type(stats["archived_count"]) is int and stats["archived_count"] > 0,
            "archive_not_observed",
        )
        require(stats["last_archived_wal"] is not None, "archive_not_observed")
        validate_wal_path("pg_wal/" + stats["last_archived_wal"])
        return {
            key: stats.get(key)
            for key in (
                "archived_count",
                "failed_count",
                "last_archived_wal",
                "last_archived_time",
                "last_failed_wal",
                "last_failed_time",
                "stats_reset",
            )
        } | {"continuity": "NOT VERIFIED"}
    except (KeyError, TypeError):
        raise BackupSafetyError("invalid_archiver_observation") from None
