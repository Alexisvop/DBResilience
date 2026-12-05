"""Phase 3 PITR controller for the isolated `dbresilience_pitr` lab.

Dry-run by default: it prints the plan and runs only read-only inspection. `--execute`
additionally requires `--confirm dbresilience_pitr`. Before every mutation the controller
validates the observed container and volume identities. Each execution writes a private
run record (commands, exit codes, outputs, UTC and monotonic events) under
`.local/pitr/runs/`. Sanitized derivatives are published separately after review.
"""

import argparse
import json
import os
import random
import re
import secrets
import shutil
import sys
import time
import uuid
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from dbresilience import integrity
from dbresilience.backup import archive_health, backup_plan, validate_backup_info
from dbresilience.backup_safety import (
    PORTS,
    PROJECT,
    RECOVERY_DATA,
    STANZA,
    VOLUMES,
    BackupSafetyError,
    Identity,
    require,
    validate_container,
    validate_disposable_volume,
    validate_volume,
)
from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.database import seed as seed_accounts
from dbresilience.execution import run_command
from dbresilience.recovery import RecoveryTarget, observed_rpo, observed_rto, prepare_restore
from dbresilience.transfers import transfer

ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT / ".local/pitr/.env"
STATE_FILE = ROOT / ".local/pitr/state.json"
RUNS = ROOT / ".local/pitr/runs"
COMPOSE_FILE = ROOT / "compose.pitr.yaml"
PRIMARY = f"{PROJECT}-primary-1"
RECOVERY = f"{PROJECT}-recovery-1"
PITR02 = f"{PROJECT}-pitr02-1"
SEGMENT = re.compile(r"[0-9A-F]{24}")
REQUIRED_RESTORE_BYTES = 2 * 1024**3
MISSING_WAL_FATAL = "recovery ended before configured recovery target was reached"

PLANS = {
    "status": ["read-only: inspect containers, volumes and pgBackRest info"],
    "up": ["compose up -d --wait primary", "read-only SQL identity and settings"],
    "stanza": ["pgbackrest stanza-create", "pgbackrest check", "pg_stat_archiver health"],
    "seed": ["seed 10 synthetic accounts", "N synthetic transfers", "integrity check"],
    "backup": [
        "snapshot of synthetic rows (reference for BK-01)",
        "pgbackrest backup --type=full --no-expire-auto",
        "pgbackrest info (validated) and verify --set=<label>",
    ],
    "bk01": [
        "require absent recovery container and empty recovery volume (checked in a container)",
        "pgbackrest restore --type=immediate --target-action=pause into the recovery volume",
        "compose up -d --wait recovery; wait for paused replay",
        "integrity + exact row comparison with the backup snapshot; RTO",
        "compose stop recovery",
    ],
    "reset-recovery": [
        "DESTRUCTIVE (disposable only): remove recovery/pitr02 containers",
        "remove volumes recovery_data, pitr02_repository, pitr02_wal_archive after label checks",
    ],
    "pitr01": [
        "batch A transfers (client ACK recorded), pg_switch_wal",
        "pg_create_restore_point + snapshot, pg_switch_wal",
        "batch B transfers (client ACK recorded)",
        "DESTRUCTIVE (synthetic primary): TRUNCATE transfers and ledger_entries",
        "pgbackrest check (archives current WAL)",
        "restore --type=name to the restore point into the empty recovery volume",
        "verify target reached, A included, B excluded, integrity; RPO and RTO",
    ],
    "pitr02": [
        "copy repository + archive into disposable pitr02 volumes (originals read-only)",
        "DESTRUCTIVE (copy only): delete the batch-A WAL segment from the copy",
        "restore from the copy to the PITR-01 restore point; start without network",
        "expect a visible failure: recovery ended before the target; no readiness",
    ],
    "archive-fail": [
        "make the archive directories unwritable inside the primary (modes recorded)",
        "one transfer + pg_switch_wal; expect failed_count increase and WAL retained",
        "restore the exact modes (always); expect the segment archived and check passing",
    ],
    "down": ["compose stop primary recovery (graceful)"],
}
MUTATING = set(PLANS) - {"status"}


class PitrError(RuntimeError):
    """A fixed diagnostic code, without credentials or untrusted output."""


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def compose(*args, profiles=()):
    profile_args = [word for profile in profiles for word in ("--profile", profile)]
    return (
        "docker",
        "compose",
        "--env-file",
        str(ENV_FILE),
        "-p",
        PROJECT,
        "-f",
        str(COMPOSE_FILE),
        *profile_args,
        *args,
    )


def compose_run(service, entrypoint, *args, profile):
    return compose(
        "run", "--rm", "--no-deps", "-T", "--entrypoint", entrypoint, service, *args,
        profiles=(profile,),
    )  # fmt: skip


# ---------------------------------------------------------------- native observations
def container_observation(raw):
    """Normalize `docker inspect` output; configured bindings survive a stopped container."""
    networks = list(raw["NetworkSettings"]["Networks"])
    require(len(networks) == 1, "unexpected_networks")
    bindings = raw["HostConfig"].get("PortBindings") or {}
    return {
        "name": raw["Name"].lstrip("/"),
        "id": raw["Id"],
        "image": raw["Config"]["Image"],
        "labels": raw["Config"].get("Labels") or {},
        "privileged": raw["HostConfig"]["Privileged"],
        "network": networks[0],
        "state": raw["State"]["Status"],
        "ports": {k: [(b["HostIp"], int(b["HostPort"])) for b in v] for k, v in bindings.items()},
        "mounts": [
            (m["Type"], m.get("Name", m.get("Source")), m["Destination"], m["RW"])
            for m in raw["Mounts"]
        ],
    }


def volume_observation(raw):
    return {
        "name": raw["Name"],
        "labels": raw.get("Labels") or {},
        "driver": raw["Driver"],
        "options": raw.get("Options") or {},
    }


# ---------------------------------------------------------------- pure evaluations
def segment_after(a, b):
    """True when WAL segment name `a` follows `b` on the same timeline."""
    require(SEGMENT.fullmatch(a) and SEGMENT.fullmatch(b), "invalid_wal_segment")
    require(a[:8] == b[:8], "different_timelines")
    return int(a[8:], 16) > int(b[8:], 16)


def evaluate_restore(reference, restored, integrity_result, *, pause_state):
    checks = {
        "integrity_ok": integrity_result.get("ok") is True,
        "paused_at_target": pause_state == "paused",
        "accounts_equal": restored["accounts"] == reference["accounts"],
        "transfer_ids_equal": restored["transfer_ids"] == reference["transfer_ids"],
        "ledger_rows_equal": restored["ledger_rows"] == reference["ledger_rows"],
    }
    return {"checks": checks, "status": "passed" if all(checks.values()) else "failed"}


def evaluate_pitr01(reference, restored, integrity_result, *, pause_state, batch_a, batch_b):
    result = evaluate_restore(reference, restored, integrity_result, pause_state=pause_state)
    recovered = set(restored["transfer_ids"])
    result["checks"]["batch_a_included"] = bool(batch_a) and set(batch_a) <= recovered
    result["checks"]["batch_b_excluded"] = bool(batch_b) and not set(batch_b) & recovered
    result["status"] = "passed" if all(result["checks"].values()) else "failed"
    return result


def evaluate_missing_wal(*, exit_code, running, log_text, removed_segment):
    """Pass only on a visible failure that never reached or paused at the target.

    With hot_standby the server may briefly accept read-only connections after reaching
    consistency and before it needs the missing segment. That window is recorded as a
    finding: a readiness probe alone would report a pre-target database as healthy.
    """
    reached = ("recovery stopping at", "recovery has paused", "pausing at the end of recovery")
    checks = {
        "server_exited": running is False,
        "nonzero_exit": type(exit_code) is int and exit_code != 0,
        "target_not_reached_reported": MISSING_WAL_FATAL in log_text,
        "target_never_reached_or_paused": not any(marker in log_text for marker in reached),
    }
    return {
        "checks": checks,
        "removed_segment_mentioned": removed_segment in log_text,
        "read_only_window_before_failure": "ready to accept read-only connections" in log_text,
        "status": "passed" if all(checks.values()) else "failed",
    }


def evaluate_archive_failure(before, during, after, *, segment, retained, ready_file):
    checks = {
        "failure_counted": during["failed_count"] > before["failed_count"],
        "failed_segment_reported": during["last_failed_wal"] == segment,
        "no_false_success": during["archived_count"] == before["archived_count"],
        "wal_retained_in_pg_wal": retained is True,
        "ready_status_kept": ready_file is True,
        "archived_after_repair": after["archived_count"] > during["archived_count"]
        and after["last_archived_wal"] is not None
        and not segment_after(segment, after["last_archived_wal"]),
    }
    return {"checks": checks, "status": "passed" if all(checks.values()) else "failed"}


# ---------------------------------------------------------------- run context
class Run:
    def __init__(self, command, execute, runs=None):
        self.command = command
        self.execute = execute
        runs = RUNS if runs is None else runs
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.id = f"{stamp}-{command}-{secrets.token_hex(3)}"
        self.dir = runs / self.id
        self.events = []
        self.result = {"run_id": self.id, "command": command, "started_utc": utc()}
        self.counter = 0
        if execute:
            runs.mkdir(parents=True, mode=0o700, exist_ok=True)
            runs.chmod(0o700)
            self.dir.mkdir(mode=0o700)

    def event(self, name, **data):
        item = {"event": name, "utc": utc(), "monotonic": time.monotonic(), **data}
        self.events.append(item)
        return item["monotonic"]

    def _command(self, name, argv, timeout, ok, record_output=True):
        self.counter += 1
        started = time.monotonic()
        result = run_command(argv, timeout=timeout, capture_output=True, text=True)
        if self.execute and record_output:
            log = self.dir / f"{self.counter:02d}-{name}.log"
            log.write_text(
                f"$ {' '.join(argv)}\n--- stdout\n{result.stdout}\n--- stderr\n{result.stderr}"
            )
            log.chmod(0o600)
        self.event(
            name,
            argv=list(argv),
            exit_code=result.returncode,
            seconds=round(time.monotonic() - started, 3),
        )
        if ok is not None and result.returncode not in ok:
            raise PitrError(f"{name}_failed_exit_{result.returncode}")
        return result

    def read(self, name, argv, *, timeout=60, ok=(0,), record_output=True):
        return self._command(name, argv, timeout, ok, record_output)

    def mutate(self, name, argv, *, timeout=300, ok=(0,)):
        require(self.execute, "dry_run_cannot_mutate")
        return self._command(name, argv, timeout, ok)

    def save(self, status):
        self.result |= {"finished_utc": utc(), "status": status, "events": self.events}
        if self.execute:
            path = self.dir / "result.json"
            path.write_text(json.dumps(self.result, indent=2, default=str))
            path.chmod(0o600)


def load_state():
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}


def save_state(state):
    temporary = STATE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, default=str))
    temporary.chmod(0o600)
    os.replace(temporary, STATE_FILE)


# ---------------------------------------------------------------- Docker guards
def inspect(run, kind, name):
    # Raw container inspect output contains Config.Env, which holds credentials: never log it.
    result = run.read(
        f"inspect-{kind}", ("docker", kind, "inspect", name), ok=None, record_output=False
    )
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)[0]


def guard_volumes(run, *logical):
    observed = {}
    for name in logical:
        raw = inspect(run, "volume", f"{PROJECT}_{name}")
        require(raw is not None, f"missing_volume_{name}")
        observed[name] = volume_observation(raw)
        validate_volume(observed[name], name, VOLUMES[name])
    return observed


def guard_primary(run, state="running"):
    raw = inspect(run, "container", PRIMARY)
    require(raw is not None, "primary_absent")
    observation = container_observation(raw)
    validate_container(observation, "primary", state=state)
    guard_volumes(run, "primary_data", "repository", "wal_archive")
    return observation


def container_exists(run, name):
    return inspect(run, "container", name) is not None


def pgbackrest(run, operation, *, label=None, timeout=600):
    plan = backup_plan(operation, backup_label=label)
    argv = ("docker", "exec", "-u", "postgres", PRIMARY, *plan.argv)
    method = run.mutate if plan.changes_state else run.read
    return method(f"pgbackrest-{operation}", argv, timeout=timeout)


# ---------------------------------------------------------------- SQL helpers
def configs():
    config = Config.load(ENV_FILE)
    require(config.project == PROJECT and config.port == PORTS["primary"], "wrong_pitr_config")
    return config, replace(config, port=PORTS["recovery"])


def admin_row(config, sql, params=()):
    with connect(config, admin=True) as conn:
        return conn.execute(sql, params).fetchone()


def cluster_identity(config):
    row = admin_row(config, "SELECT system_identifier::text AS id FROM pg_control_system()")
    identity = Identity(PROJECT, STANZA, row["id"])
    identity.validate()
    return identity


def archiver(config):
    row = admin_row(
        config,
        "SELECT archived_count, failed_count, last_archived_wal, last_failed_wal, "
        "last_archived_time, last_failed_time FROM pg_stat_archiver",
    )
    return {key: (str(value) if "time" in key and value else value) for key, value in row.items()}


def snapshot(config):
    with connect(config) as conn:
        accounts = conn.execute("SELECT account_id, balance_cents FROM accounts ORDER BY 1")
        transfers = conn.execute("SELECT transfer_id::text AS id FROM transfers ORDER BY 1")
        ledger = conn.execute("SELECT count(*) AS n FROM ledger_entries").fetchone()["n"]
        return {
            "accounts": [[r["account_id"], r["balance_cents"]] for r in accounts.fetchall()],
            "transfer_ids": [r["id"] for r in transfers.fetchall()],
            "ledger_rows": ledger,
        }


def batch_rng(args, run, label):
    """Distinct per run and batch, so UUIDs never collide with earlier runs; seed recorded."""
    seed = f"{args.seed}:{run.id}:{label}"
    run.event("rng-seed", label=label, seed=seed)
    return random.Random(seed)


def transfer_batch(config, rng, count):
    """Synthetic transfers; a transfer counts as acknowledged only after COMMIT returned."""
    acks = {}
    for _ in range(count):
        source, destination = rng.sample(range(1, 11), 2)
        transfer_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))
        result = transfer(config, source, destination, rng.randint(100, 2000), transfer_id)
        require(result["replayed"] is False, "unexpected_idempotent_replay")
        acks[transfer_id] = utc()
    return acks


def wal_segment(config):
    return admin_row(config, "SELECT pg_walfile_name(pg_current_wal_lsn()) AS s")["s"]


def switch_wal(config):
    return str(admin_row(config, "SELECT pg_switch_wal() AS l")["l"])


def wait_for(predicate, *, timeout, interval=1.0, code):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise PitrError(code)


# ---------------------------------------------------------------- recovery helpers
def require_empty_recovery(run):
    for name in (RECOVERY, PITR02):
        require(not container_exists(run, name), "existing_target_container")
    listing = run.mutate(
        "destination-check",
        compose_run("recovery", "find", RECOVERY_DATA, "-mindepth", "1", "-maxdepth", "1",
                    profile="recovery"),
        timeout=120,
    )  # fmt: skip
    require(listing.stdout.strip() == "", "nonempty_destination")
    return guard_volumes(run, "recovery_data")["recovery_data"]


def restore_facts(run, primary, recovery_volume, identity, info_raw, state, **checks):
    volumes = guard_volumes(run, "repository", "wal_archive")
    return {
        "target_pgdata": RECOVERY_DATA,
        "target_container_exists": False,
        "destination_empty": True,
        "primary": primary,
        "volume": recovery_volume,
        "repository_volume": volumes["repository"],
        "archive_volume": volumes["wal_archive"],
        "cluster_id": state["cluster_id"],
        "stanza": STANZA,
        "postgres_major": 18,
        "free_bytes": shutil.disk_usage("/var/lib/docker").free,
        "required_bytes": REQUIRED_RESTORE_BYTES,
        "backup_info": info_raw,
        "backup_verified": state["backup"].get("verified") is True,
        **checks,
    }


def start_recovery_and_wait(run, recovery_config):
    run.mutate(
        "recovery-up",
        compose("up", "-d", "--wait", "--wait-timeout", "300", "recovery", profiles=("recovery",)),
        timeout=360,
    )
    raw = inspect(run, "container", RECOVERY)
    validate_container(container_observation(raw), "recovery", state="running")

    def paused():
        row = admin_row(
            recovery_config,
            "SELECT pg_is_in_recovery() AS r, pg_get_wal_replay_pause_state() AS s",
        )
        return row["s"] if row["r"] and row["s"] == "paused" else None

    return wait_for(paused, timeout=180, code="recovery_target_not_paused")


def recovery_logs(run, name):
    result = run.read(f"logs-{name}", ("docker", "logs", name), ok=None)
    return result.stdout + result.stderr


# ---------------------------------------------------------------- commands
def cmd_status(run, args):
    out = {}
    for name in (PRIMARY, RECOVERY, PITR02):
        raw = inspect(run, "container", name)
        out[name] = raw and {"state": raw["State"]["Status"], "exit": raw["State"]["ExitCode"]}
    out["volumes"] = {
        name: inspect(run, "volume", f"{PROJECT}_{name}") is not None for name in VOLUMES
    }
    if out[PRIMARY] and out[PRIMARY]["state"] == "running":
        guard_primary(run)
        info = pgbackrest(run, "info")
        out["backups"] = [b["label"] for b in json.loads(info.stdout)[0].get("backup", [])]
    out["state"] = {k: v for k, v in load_state().items() if k in {"cluster_id", "backup"}}
    if "backup" in out["state"]:
        out["state"]["backup"] = {k: out["state"]["backup"].get(k) for k in ("label", "verified")}
    return out


def cmd_up(run, args):
    if container_exists(run, PRIMARY):
        raw = inspect(run, "container", PRIMARY)
        validate_container(container_observation(raw), "primary", state=raw["State"]["Status"])
    run.mutate("primary-up", compose("up", "-d", "--wait", "--wait-timeout", "180", "primary"))
    guard_primary(run)
    config, _ = configs()
    identity = cluster_identity(config)
    state = load_state()
    if "cluster_id" in state:
        require(state["cluster_id"] == identity.cluster_id, "cluster_identity_changed")
    state["cluster_id"] = identity.cluster_id
    save_state(state)
    settings = admin_row(
        config,
        "SELECT current_setting('archive_mode') AS archive_mode, "
        "current_setting('wal_level') AS wal_level, current_setting('fsync') AS fsync, "
        "current_setting('data_checksums') AS data_checksums, version() AS version",
    )
    return {"cluster_id": identity.cluster_id, "settings": settings, "archiver": archiver(config)}


def cmd_stanza(run, args):
    guard_primary(run)
    config, _ = configs()
    pgbackrest(run, "stanza-create")
    pgbackrest(run, "check", timeout=180)
    stats = archiver(config)
    return {"archiver": archive_health(stats, repository_available=True, archive_exit_code=0)}


def cmd_seed(run, args):
    guard_primary(run)
    config, _ = configs()
    inserted = seed_accounts(config)["inserted"]
    acks = transfer_batch(config, batch_rng(args, run, "seed"), args.transfers)
    check = integrity.verify(config)
    require(check["ok"], "integrity_failed_after_seed")
    return {"seed": args.seed, "accounts_inserted": inserted, "acks": acks, "integrity": check}


def cmd_backup(run, args):
    guard_primary(run)
    config, _ = configs()
    identity = cluster_identity(config)
    check = integrity.verify(config)
    require(check["ok"], "integrity_failed_before_backup")
    reference = snapshot(config)
    started = run.event("backup-started")
    pgbackrest(run, "full", timeout=900)
    finished = run.event("backup-finished")
    info = pgbackrest(run, "info")
    backups = json.loads(info.stdout)[0]["backup"]
    label = [b for b in backups if b["type"] == "full"][-1]["label"]
    backup = validate_backup_info(info.stdout, identity, label)
    pgbackrest(run, "verify", label=label, timeout=600)
    state = load_state()
    require(state.get("cluster_id") == identity.cluster_id, "cluster_identity_changed")
    state["backup"] = {
        "label": label,
        "verified": True,
        "archive": backup["archive"],
        "lsn": backup.get("lsn"),
        "timestamp": backup["timestamp"],
        "snapshot": reference,
        "integrity": check,
    }
    save_state(state)
    return {
        "label": label,
        "backup_seconds": round(finished - started, 3),
        "archive": backup["archive"],
        "lsn": backup.get("lsn"),
        "size": backup.get("info", {}).get("size"),
        "repository_size": backup.get("info", {}).get("repository", {}).get("size"),
        "integrity_before_backup": check,
        "reference_transfers": len(reference["transfer_ids"]),
    }


def _restore_and_validate(run, *, target, state, checks, decision):
    config, recovery_config = configs()
    identity = Identity(PROJECT, STANZA, state["cluster_id"])
    primary = guard_primary(run)
    recovery_volume = require_empty_recovery(run)
    info = pgbackrest(run, "info")
    facts = restore_facts(run, primary, recovery_volume, identity, info.stdout, state, **checks)
    plan = prepare_restore(identity, target, state["backup"]["label"], facts)
    events = {"decision": decision}
    events["restore_started"] = run.event("restore-started")
    run.mutate(
        "pgbackrest-restore",
        compose_run("recovery", plan.argv[0], *plan.argv[1:], profile="recovery"),
        timeout=900,
    )
    events["restore_finished"] = run.event("restore-finished")
    run.mutate(
        "restored-auto-conf",
        compose_run("recovery", "cat", f"{RECOVERY_DATA}/postgresql.auto.conf", profile="recovery"),
    )
    pause_state = start_recovery_and_wait(run, recovery_config)
    events["startup_finished"] = run.event("recovery-paused")
    check = integrity.verify(recovery_config)
    restored = snapshot(recovery_config)
    events["validated"] = run.event("validated")
    logs = recovery_logs(run, RECOVERY)
    return check, restored, pause_state, events, logs, plan


def cmd_bk01(run, args):
    state = load_state()
    require("backup" in state, "no_verified_backup")
    decision = run.event("recovery-decision")
    reference = state["backup"]["snapshot"]
    check, restored, pause_state, events, logs, plan = _restore_and_validate(
        run,
        target=RecoveryTarget("immediate", "consistent", 1),
        state=state,
        checks={"required_wal_verified": True, "target_after_backup": True},
        decision=decision,
    )
    result = evaluate_restore(reference, restored, check, pause_state=pause_state)
    rto = (
        observed_rto(events, integrity_validated=result["checks"]["integrity_ok"])
        if (result["status"] == "passed")
        else None
    )
    run.mutate("recovery-stop", compose("stop", "recovery", profiles=("recovery",)), timeout=180)
    return {
        "scenario": "BK-01",
        "backup_label": state["backup"]["label"],
        "restore_argv": list(plan.argv),
        "evaluation": result,
        "integrity": check,
        "restored_transfers": len(restored["transfer_ids"]),
        "rto": rto,
        "rpo": "not applicable: immediate target is the backup consistency point",
        "consistent_log": "consistent recovery state reached" in logs,
        "paused_log": "recovery has paused" in logs or "pausing at the end of recovery" in logs,
    }


def cmd_reset_recovery(run, args):
    run.mutate(
        "remove-disposable-containers",
        compose("rm", "-s", "-f", "recovery", "pitr02", profiles=("recovery", "pitr02")),
        timeout=180,
    )
    removed = []
    for logical in ("recovery_data", "pitr02_repository", "pitr02_wal_archive"):
        raw = inspect(run, "volume", f"{PROJECT}_{logical}")
        if raw is None:
            continue
        validate_disposable_volume(volume_observation(raw), logical)
        run.mutate(f"remove-volume-{logical}", ("docker", "volume", "rm", raw["Name"]))
        removed.append(raw["Name"])
    guard_volumes(run, "primary_data", "repository", "wal_archive")
    return {"removed_volumes": removed, "protected_volumes_present": True}


def cmd_pitr01(run, args):
    state = load_state()
    require(state.get("backup", {}).get("verified") is True, "no_verified_backup")
    guard_primary(run)
    config, _ = configs()
    require(integrity.verify(config)["ok"], "integrity_failed_before_pitr01")
    batch_a = transfer_batch(config, batch_rng(args, run, "batch-a"), args.transfers)
    segment_a = wal_segment(config)
    switch_wal(config)
    name = f"phase3_pitr01_{secrets.token_hex(4)}"
    point_lsn = str(admin_row(config, "SELECT pg_create_restore_point(%s) AS l", (name,))["l"])
    point_segment = admin_row(config, "SELECT pg_walfile_name(%s::pg_lsn) AS s", (point_lsn,))["s"]
    reference = snapshot(config)
    switch_wal(config)
    batch_b = transfer_batch(config, batch_rng(args, run, "batch-b"), args.transfers)
    before_damage = integrity.verify(config)
    run.event("synthetic-damage", statement="TRUNCATE lab.transfers, lab.ledger_entries")
    with connect(config, admin=True) as conn:
        conn.execute("TRUNCATE lab.ledger_entries, lab.transfers")
    after_damage = integrity.verify(config)
    pgbackrest(run, "check", timeout=180)
    stats = archiver(config)
    backup_stop = state["backup"]["archive"]["stop"]
    require(segment_after(segment_a, backup_stop), "batch_a_not_after_backup")
    require(segment_after(point_segment, segment_a), "restore_point_not_after_batch_a")
    wal_ok = stats["last_archived_wal"] is not None and not segment_after(
        point_segment, stats["last_archived_wal"][:24]
    )
    state["pitr01"] = {
        "restore_point": name,
        "restore_point_lsn": point_lsn,
        "restore_point_segment": point_segment,
        "batch_a_segment": segment_a,
        "batch_a": batch_a,
        "batch_b": batch_b,
        "reference": reference,
    }
    save_state(state)
    decision = run.event("recovery-decision")
    check, restored, pause_state, events, logs, plan = _restore_and_validate(
        run,
        target=RecoveryTarget("name", name, 1),
        state=state,
        checks={"required_wal_verified": wal_ok, "target_after_backup": True},
        decision=decision,
    )
    result = evaluate_pitr01(
        reference, restored, check, pause_state=pause_state, batch_a=batch_a, batch_b=batch_b
    )
    rpo = observed_rpo(batch_a | batch_b, restored["transfer_ids"])
    rto = observed_rto(events, integrity_validated=True) if result["status"] == "passed" else None
    run.mutate("recovery-stop", compose("stop", "recovery", profiles=("recovery",)), timeout=180)
    return {
        "scenario": "PITR-01",
        "backup_label": state["backup"]["label"],
        "restore_point": name,
        "restore_point_lsn": point_lsn,
        "segments": {"backup_stop": backup_stop, "batch_a": segment_a, "point": point_segment},
        "restore_argv": list(plan.argv),
        "primary_integrity_before_damage": before_damage,
        "primary_integrity_after_damage": after_damage,
        "archiver_after_check": stats,
        "evaluation": result,
        "integrity": check,
        "rpo": rpo,
        "rto": rto,
        "target_log": f'recovery stopping at restore point "{name}"' in logs,
    }


def cmd_pitr02(run, args):
    state = load_state()
    pitr01 = state.get("pitr01")
    require(pitr01 is not None, "pitr01_required")
    segment = pitr01["batch_a_segment"]
    require(SEGMENT.fullmatch(segment), "invalid_wal_segment")
    guard_primary(run)
    for logical in ("pitr02_repository", "pitr02_wal_archive"):
        require(inspect(run, "volume", f"{PROJECT}_{logical}") is None, "pitr02_copy_exists")
    recovery_volume = require_empty_recovery(run)
    copy = (
        "set -eu; "
        'test -z "$(ls -A /var/lib/pgbackrest | grep -vx archive)"; '
        'test -z "$(ls -A /var/lib/pgbackrest/archive)"; '
        "cp -a /src/repository/backup /var/lib/pgbackrest/; "
        "cp -a /src/archive/. /var/lib/pgbackrest/archive/"
    )
    run.mutate("pitr02-copy", compose_run("pitr02-copy", "sh", "-c", copy, profile="pitr02"))
    for logical in ("pitr02_repository", "pitr02_wal_archive"):
        guard_volumes(run, logical)
    delete = f"find /var/lib/pgbackrest/archive/{STANZA} -type f -name '{segment}-*' -print -delete"
    removed = run.mutate(
        "pitr02-delete-segment", compose_run("pitr02-copy", "sh", "-c", delete, profile="pitr02")
    )
    removed_files = [line for line in removed.stdout.splitlines() if line.strip()]
    require(len(removed_files) == 1, "expected_exactly_one_segment_in_copy")
    # The restore plan is validated against the original repository; the copy differs only
    # by the deleted segment.
    identity = Identity(PROJECT, STANZA, state["cluster_id"])
    info = pgbackrest(run, "info")
    facts = restore_facts(
        run,
        guard_primary(run),
        recovery_volume,
        identity,
        info.stdout,
        state,
        required_wal_verified=True,
        target_after_backup=True,
    )
    target = RecoveryTarget("name", pitr01["restore_point"], 1)
    plan = prepare_restore(identity, target, state["backup"]["label"], facts)
    run.mutate(
        "pgbackrest-restore-from-copy",
        compose_run("pitr02", plan.argv[0], *plan.argv[1:], profile="pitr02"),
        timeout=900,
    )
    run.mutate("pitr02-start", compose("up", "-d", "pitr02", profiles=("pitr02",)), timeout=120)

    def exited():
        raw = inspect(run, "container", PITR02)
        return raw if raw and raw["State"]["Status"] == "exited" else None

    try:
        raw = wait_for(exited, timeout=240, interval=2, code="pitr02_server_still_running")
    except PitrError:
        raw = inspect(run, "container", PITR02)
    logs = recovery_logs(run, PITR02)
    result = evaluate_missing_wal(
        exit_code=raw["State"]["ExitCode"],
        running=raw["State"]["Running"],
        log_text=logs,
        removed_segment=segment,
    )
    if raw["State"]["Running"]:
        run.mutate("pitr02-stop", compose("stop", "pitr02", profiles=("pitr02",)), timeout=180)
    return {
        "scenario": "PITR-02",
        "removed_from_copy": removed_files,
        "target": pitr01["restore_point"],
        "exit_code": raw["State"]["ExitCode"],
        "evaluation": result,
        "fatal_lines": [line for line in logs.splitlines() if "FATAL" in line][:5],
        "archive_get_lines": [line for line in logs.splitlines() if segment in line][:5],
    }


def cmd_archive_fail(run, args):
    guard_primary(run)
    config, _ = configs()
    listing = run.read(
        "archive-dir-modes",
        ("docker", "exec", "-u", "root", PRIMARY, "find", f"/var/lib/pgbackrest/archive/{STANZA}",
         "-type", "d", "-printf", "%m %p\\n"),
    )  # fmt: skip
    modes = [line.split(" ", 1) for line in listing.stdout.splitlines() if line.strip()]
    require(modes and all(re.fullmatch(r"[0-7]{3,4}", m) for m, _ in modes), "bad_mode_listing")
    before = archiver(config)
    segment = None
    try:
        for _, path in modes:
            run.mutate(
                "archive-lock", ("docker", "exec", "-u", "root", PRIMARY, "chmod", "a-w", path)
            )
        transfer_batch(config, batch_rng(args, run, "archive-fail"), 1)
        segment = wal_segment(config)
        switch_wal(config)

        def failed():
            stats = archiver(config)
            return stats if stats["last_failed_wal"] == segment else None

        during = wait_for(failed, timeout=90, code="archive_failure_not_observed")
        retained = admin_row(
            config, "SELECT count(*) = 1 AS ok FROM pg_ls_waldir() WHERE name = %s", (segment,)
        )["ok"]
        ready = admin_row(
            config,
            "SELECT count(*) = 1 AS ok FROM pg_ls_archive_statusdir() WHERE name = %s",
            (segment + ".ready",),
        )["ok"]
    finally:
        for mode, path in modes:
            run.mutate(
                "archive-unlock", ("docker", "exec", "-u", "root", PRIMARY, "chmod", mode, path)
            )
    restored = run.read(
        "archive-dir-modes-after",
        ("docker", "exec", "-u", "root", PRIMARY, "find", f"/var/lib/pgbackrest/archive/{STANZA}",
         "-type", "d", "-printf", "%m %p\\n"),
    )  # fmt: skip
    require(
        sorted(line.split(" ", 1) for line in restored.stdout.splitlines() if line.strip())
        == sorted(modes),
        "archive_modes_not_restored",
    )
    switch_wal(config)  # wakes the archiver, which otherwise waits after repeated failures

    def archived():
        stats = archiver(config)
        done = stats["last_archived_wal"] and not segment_after(
            segment, stats["last_archived_wal"][:24]
        )
        return stats if done else None

    after = wait_for(archived, timeout=150, interval=2, code="archive_not_recovered")
    pgbackrest(run, "check", timeout=180)
    result = evaluate_archive_failure(
        before, during, after, segment=segment, retained=retained, ready_file=ready
    )
    return {
        "scenario": "ARCH-FAIL",
        "segment": segment,
        "archiver_before": before,
        "archiver_during": during,
        "archiver_after": after,
        "evaluation": result,
        "modes_restored": True,
    }


def cmd_down(run, args):
    run.mutate("stop", compose("stop", "primary", "recovery", profiles=("recovery",)), timeout=300)
    return {"stopped": True}


COMMANDS = {
    "status": cmd_status,
    "up": cmd_up,
    "stanza": cmd_stanza,
    "seed": cmd_seed,
    "backup": cmd_backup,
    "bk01": cmd_bk01,
    "reset-recovery": cmd_reset_recovery,
    "pitr01": cmd_pitr01,
    "pitr02": cmd_pitr02,
    "archive-fail": cmd_archive_fail,
    "down": cmd_down,
}


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm", default="")
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--transfers", type=int, default=5, choices=range(1, 51))
    return parser.parse_args(argv)


def authorized(args):
    if args.command not in MUTATING:
        return True
    if not args.execute:
        return False
    require(args.confirm == PROJECT, "confirmation_must_name_the_project")
    return True


def main(argv=None):
    args = parse(argv)
    try:
        execute = authorized(args)
    except BackupSafetyError as error:
        print(json.dumps({"status": "refused", "error": str(error)}), file=sys.stderr)
        return 2
    if not execute:
        print(json.dumps({"dry_run": True, "command": args.command, "plan": PLANS[args.command]},
                         indent=2))  # fmt: skip
        return 0
    run = Run(args.command, execute=args.command in MUTATING)
    try:
        output = COMMANDS[args.command](run, args)
        status = (output or {}).get("evaluation", {}).get("status", "passed")
        run.result["output"] = output
    except (BackupSafetyError, PitrError) as error:
        run.result["error"] = str(error)
        run.save("refused" if isinstance(error, BackupSafetyError) else "failed")
        print(json.dumps({"status": run.result["status"], "error": str(error), "run": run.id}),
              file=sys.stderr)  # fmt: skip
        return 2 if isinstance(error, BackupSafetyError) else 3
    run.save(status)
    print(json.dumps({"run": run.id, "status": status, "output": output}, indent=2, default=str))
    return 0 if status == "passed" else 1
