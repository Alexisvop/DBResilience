"""Isolated restore planning, target semantics and measurement calculations, without SQL."""

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from dbresilience.backup import CommandPlan, pgbackrest_args, validate_backup_info
from dbresilience.backup_safety import (
    RECOVERY_DATA,
    Identity,
    require,
    validate_container,
    validate_storage,
    validate_volume,
)


@dataclass(frozen=True)
class RecoveryTarget:
    kind: str
    value: str
    timeline: int
    exclusive: bool = False

    def options(self):
        require(
            type(self.timeline) is int and 1 <= self.timeline <= 4294967295,
            "explicit_timeline_required",
        )
        require(type(self.exclusive) is bool, "invalid_target_exclusivity")
        require(self.kind in {"name", "time", "lsn", "immediate"}, "invalid_restore_target")
        require(type(self.value) is str, "invalid_restore_target")
        if self.kind == "name":
            require(re.fullmatch(r"phase3_[a-z0-9_]{1,48}", self.value), "invalid_restore_point")
        elif self.kind == "time":
            require(
                re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", self.value),
                "utc_target_required",
            )
            try:
                datetime.fromisoformat(self.value)
            except ValueError:
                require(False, "invalid_restore_time")
        elif self.kind == "lsn":
            require(re.fullmatch(r"[0-9A-F]{1,8}/[0-9A-F]{1,8}", self.value), "invalid_lsn")
        else:
            require(self.value == "consistent", "explicit_consistent_target_required")
        require(
            not self.exclusive or self.kind in {"time", "lsn"},
            "exclusivity_not_supported_for_target",
        )
        # pgBackRest 2.60 rejects --target-timeline for --type=immediate (error 031): an
        # immediate target ends at the backup's own consistency point, on its timeline.
        result = (f"--type={self.kind}",)
        if self.kind != "immediate":
            result += (f"--target-timeline={self.timeline}",)
        result += ("--target-action=pause",)
        if self.kind != "immediate":
            result += (f"--target={self.value}",)
        if self.exclusive:
            result += ("--target-exclusive",)
        return result


def prepare_restore(identity: Identity, target: RecoveryTarget, backup_label, facts):
    """Validate fresh observations, then return the restore command plan; never restore.

    `facts` must come from the controller's own inspection immediately before execution:
    native container/volume inspect output, the emptiness check run inside a container on
    the recovery volume, native `pgbackrest info` JSON and archive observations.
    """
    identity.validate()
    options = target.options()
    require(facts.get("target_pgdata") == RECOVERY_DATA, "unapproved_restore_path")
    require(facts.get("target_container_exists") is False, "existing_target_container")
    require(facts.get("destination_empty") is True, "nonempty_destination")
    validate_container(facts["primary"], "primary")
    validate_volume(facts["volume"], "recovery_data", "recovery")
    validate_volume(facts["repository_volume"], "repository", "repository")
    validate_volume(facts["archive_volume"], "wal_archive", "archive")
    require(facts.get("cluster_id") == identity.cluster_id, "incorrect_cluster_identity")
    require(facts.get("stanza") == identity.stanza, "wrong_stanza")
    require(facts.get("postgres_major") == identity.postgres_major, "wrong_major")
    validate_storage(free_bytes=facts["free_bytes"], required_bytes=facts["required_bytes"])
    backup = validate_backup_info(facts["backup_info"], identity, backup_label)
    require(facts.get("backup_verified") is True, "backup_verification_required")
    require(facts.get("required_wal_verified") is True, "required_wal_missing_or_unverified")
    require(facts.get("target_after_backup") is True, "target_must_follow_backup")
    require(
        int(backup["archive"]["start"][:8], 16) <= target.timeline, "incompatible_target_timeline"
    )
    if target.kind == "time":
        require(
            datetime.fromisoformat(target.value).timestamp() > backup["timestamp"]["stop"],
            "target_must_follow_backup",
        )
    return CommandPlan(
        "restore",
        "recovery",
        pgbackrest_args(
            f"--pg1-path={RECOVERY_DATA}",
            f"--set={backup_label}",
            "--no-delta",
            *options,
            "restore",
            recovery=True,
        ),
        True,
    )


def observed_rpo(acknowledged, recovered, *, uncertain=()):
    """Compare complete synthetic UUID sets; do not infer commit time from confirmed_at."""
    require(type(acknowledged) is dict, "invalid_acknowledgements")
    recovered, uncertain = set(recovered), set(uncertain)
    for value in set(acknowledged) | recovered | uncertain:
        try:
            require(str(UUID(value)) == value, "invalid_transaction_uuid")
        except (ValueError, TypeError, AttributeError):
            require(False, "invalid_transaction_uuid")
    require(not set(acknowledged) & uncertain, "acknowledgement_classification_overlap")
    stamps = {}
    for key, value in acknowledged.items():
        require(type(value) is str and value.endswith("Z"), "utc_ack_required")
        try:
            stamps[key] = datetime.fromisoformat(value)
        except ValueError:
            require(False, "invalid_ack_time")
    included = set(acknowledged) & recovered
    excluded = set(acknowledged) - recovered
    last = max((stamps[key] for key in included), default=None)
    latest = max(stamps.values(), default=None)
    return {
        "included_uuids": sorted(included),
        "excluded_uuids": sorted(excluded),
        "excluded_acknowledged_count": len(excluded),
        "uncertain_uuids": sorted(uncertain),
        "last_recovered_ack_utc": last.astimezone(timezone.utc).isoformat() if last else None,
        "ack_window_seconds": (latest - last).total_seconds() if last and latest else None,
        "time_interpretation": "client ACK window, not exact commit-time loss",
    }


def observed_rto(events, *, integrity_validated):
    """Same-process monotonic seconds; None is never interpreted as zero."""
    require(integrity_validated is True, "readiness_and_integrity_required")
    keys = ("decision", "restore_started", "restore_finished", "startup_finished", "validated")
    require(
        all(
            type(events.get(key)) in {int, float}
            and math.isfinite(events[key])
            and events[key] >= 0
            for key in keys
        ),
        "invalid_monotonic_events",
    )
    require(
        all(events[a] <= events[b] for a, b in zip(keys, keys[1:], strict=False)),
        "nonmonotonic_events",
    )
    return {
        "decision_to_restore_seconds": events["restore_started"] - events["decision"],
        "restore_seconds": events["restore_finished"] - events["restore_started"],
        "startup_seconds": events["startup_finished"] - events["restore_finished"],
        "validation_seconds": events["validated"] - events["startup_finished"],
        "total_rto_seconds": events["validated"] - events["decision"],
    }
