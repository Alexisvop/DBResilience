"""Phase 4 streaming-replication controller for the isolated `dbresilience_repl` lab.

Dry-run by default: it prints the plan. `--execute` additionally requires
`--confirm dbresilience_repl`. Before each mutation the controller validates the observed
containers and volumes. Promotion goes through one guard, `promotion_guard`, which refuses
unless the old primary is stopped, disconnected from the lab network and unreachable, and
the standby has replayed all the WAL it received. Run records are private
(`.local/repl/runs/`).
"""

import argparse
import json
import socket
import sys
import threading
import time
import uuid
from collections import Counter
from dataclasses import replace
from pathlib import Path

import psycopg

from dbresilience import integrity
from dbresilience.backup_safety import BackupSafetyError, require
from dbresilience.config import Config
from dbresilience.database import connect
from dbresilience.database import seed as seed_accounts
from dbresilience.pitr import (
    PitrError,
    Run,
    admin_row,
    batch_rng,
    inspect,
    snapshot,
    transfer_batch,
    utc,
    wait_for,
)
from dbresilience.recovery import observed_rpo
from dbresilience.transfers import CommitUnknown, Rejected, RolledBack, transfer

ROOT = Path(__file__).resolve().parents[2]
PROJECT = "dbresilience_repl"
IMAGE = "dbresilience-repl:pg18.6"
SERVICES = ("primary", "standby")
PORTS = {"primary": 55439, "standby": 55440}
ADDRESSES = {"primary": "172.30.4.2", "standby": "172.30.4.3"}
NETWORK = f"{PROJECT}_lab"
CONTAINER = {service: f"{PROJECT}-{service}-1" for service in SERVICES}
LABELS = {
    "org.dbresilience.scope": "phase4",
    "org.dbresilience.experiment": "streaming-replication",
}
ENV_FILE = ROOT / ".local/repl/.env"
STATE_FILE = ROOT / ".local/repl/state.json"
RUNS = ROOT / ".local/repl/runs"
COMPOSE_FILE = ROOT / "compose.repl.yaml"
READ_ONLY_SQLSTATE = "25006"
STOPPED = {"exited", "dead", "created"}

PLANS = {
    "status": ["read-only: inspect containers, volumes, roles and replication views"],
    "up": [
        "refuse if this lab already failed over (the old primary must never restart)",
        "compose up -d --wait primary standby (standby: base backup on an empty volume only)",
        "validate containers/volumes; same system identifier on both nodes",
    ],
    "seed": ["seed 10 synthetic accounts + N transfers on the primary; wait until replayed"],
    "repl01": [
        "roles: primary not in recovery, standby in recovery; a standby write must fail (25006)",
        "capture pg_stat_replication, pg_stat_wal_receiver, slot and LSN byte lag",
        "visibility latency of single transfers on the standby",
        "deliberate lag: pause standby replay, N transfers, measure bytes, resume (always)",
        "integrity on both nodes and identical snapshots after catch-up",
    ],
    "repl03": [
        "gather fencing facts with the primary running",
        "promotion_guard must refuse; the standby stays in recovery; the primary still writes",
    ],
    "repl02": [
        "background synthetic transfers with client ACK recorded",
        "DESTRUCTIVE: docker kill -s KILL primary (synthetic lab)",
        "fence: wait exited, disconnect the old primary from the lab network, verify unreachable",
        "wait until the standby replayed everything it received",
        "promotion_guard, then pg_promote(wait); first write on the new primary",
        "RPO (ACKed transfers missing), RTO breakdown, timeline, integrity, single writer",
    ],
    "down": ["compose stop (graceful); never starts anything"],
    "reset": [
        "DESTRUCTIVE: remove both containers, both volumes and the lab network after label checks",
        "only for a fresh rerun; the state file is archived into the run record",
    ],
}
MUTATING = set(PLANS) - {"status"}


# ---------------------------------------------------------------- native observations
def observe(raw):
    bindings = raw["HostConfig"].get("PortBindings") or {}
    return {
        "name": raw["Name"].lstrip("/"),
        "image": raw["Config"]["Image"],
        "labels": raw["Config"].get("Labels") or {},
        "privileged": raw["HostConfig"]["Privileged"],
        "networks": sorted(raw["NetworkSettings"]["Networks"] or {}),
        "state": raw["State"]["Status"],
        "ports": {k: [(b["HostIp"], int(b["HostPort"])) for b in v] for k, v in bindings.items()},
        "mounts": [
            (m["Type"], m.get("Name", m.get("Source")), m["Destination"], m["RW"])
            for m in raw["Mounts"]
        ],
    }


def validate_container(obs, service, *, state, networks=(NETWORK,)):
    require(service in SERVICES and obs["name"] == CONTAINER[service], "unexpected_container")
    require(obs["image"] == IMAGE, "unexpected_image")
    expected = LABELS | {
        "com.docker.compose.project": PROJECT,
        "com.docker.compose.service": service,
        "org.dbresilience.role": service,
    }
    require(all(obs["labels"].get(k) == v for k, v in expected.items()), "incorrect_labels")
    require(obs["privileged"] is False, "privileged_container")
    require(obs["ports"] == {"5432/tcp": [("127.0.0.1", PORTS[service])]}, "unsafe_ports")
    volume = ("volume", f"{PROJECT}_{service}_data", "/var/lib/postgresql", True)
    require(obs["mounts"] == [volume], "unapproved_mounts")
    require(obs["networks"] == list(networks), "unexpected_networks")
    require(obs["state"] == state, "unexpected_container_state")


def validate_volume(raw, service):
    labels = raw.get("Labels") or {}
    expected = LABELS | {
        "com.docker.compose.project": PROJECT,
        "com.docker.compose.volume": f"{service}_data",
        "org.dbresilience.role": service,
    }
    require(raw["Name"] == f"{PROJECT}_{service}_data", "unexpected_volume")
    require(all(labels.get(k) == v for k, v in expected.items()), "incorrect_volume_labels")
    require(raw["Driver"] == "local", "unexpected_volume_driver")


# ---------------------------------------------------------------- pure decisions
def lsn_bytes(lsn):
    high, low = lsn.split("/")
    return (int(high, 16) << 32) + int(low, 16)


def promotion_guard(facts):
    """Every reason that forbids promotion; empty means fenced and safe to promote."""
    reasons = []
    if facts["old_primary_state"] not in STOPPED:
        reasons.append("old_primary_running")
    if facts["old_primary_networks"]:
        reasons.append("old_primary_not_isolated")
    if facts["old_primary_reachable"] is not False:
        reasons.append("old_primary_reachable")
    if facts["old_primary_port_open"] is not False:
        reasons.append("old_primary_port_open")
    if facts["standby_in_recovery"] is not True:
        reasons.append("standby_not_in_recovery")
    receive, replay = facts["receive_lsn"], facts["replay_lsn"]
    if receive is None or replay is None or lsn_bytes(replay) < lsn_bytes(receive):
        reasons.append("replay_behind_received")
    return reasons


def passed(checks):
    return {"checks": checks, "status": "passed" if all(checks.values()) else "failed"}


def evaluate_repl01(o):
    senders = o["pg_stat_replication"]
    return passed(
        {
            "primary_not_in_recovery": o["roles"]["primary"] is False,
            "standby_in_recovery": o["roles"]["standby"] is True,
            "standby_write_refused": o["standby_write_sqlstate"] == READ_ONLY_SQLSTATE,
            "one_streaming_async_sender": len(senders) == 1
            and senders[0]["state"] == "streaming"
            and senders[0]["sync_state"] == "async"
            and senders[0]["client_addr"] == ADDRESSES["standby"],
            "receiver_streaming": o["pg_stat_wal_receiver"].get("status") == "streaming",
            "slot_active": any(s["active"] for s in o["replication_slots"]),
            "single_transfers_visible": all(v is not None for v in o["visibility_seconds"]),
            "lag_observed_while_paused": o["lag"]["replay_lag_bytes"] > 0
            and o["lag"]["paused_transfers_visible"] == 0,
            "caught_up_after_resume": o["lag"]["caught_up_seconds"] is not None,
            "integrity_both": o["integrity"]["primary"]["ok"] and o["integrity"]["standby"]["ok"],
            "snapshots_equal": o["snapshots_equal"],
        }
    )


def evaluate_repl03(o):
    return passed(
        {
            "promotion_refused": o["promotion"]["promoted"] is False,
            "refused_because_primary_running": "old_primary_running" in o["promotion"]["refused"],
            "standby_still_in_recovery": o["standby_in_recovery_after"] is True,
            "primary_still_single_writer": o["primary_write_ok"] is True,
        }
    )


def evaluate_repl02(o):
    return passed(
        {
            "load_active_at_failure": o["load"]["acknowledged"] > 0
            and o["load"]["failures_after_kill"] > 0,
            "fenced_before_promotion": o["promotion"]["refused"] == [],
            "promoted": o["promotion"]["promoted"] is True
            and o["new_primary_in_recovery"] is False,
            "timeline_advanced": o["timeline"]["after"] == o["timeline"]["before"] + 1,
            "first_write_ok": o["first_write_ok"] is True,
            "integrity_ok": o["integrity"]["ok"] is True,
            "single_writer": o["after"]["old_primary_state"] in STOPPED
            and o["after"]["old_primary_networks"] == []
            and o["after"]["old_primary_reachable"] is False
            and o["after"]["old_primary_port_open"] is False,
        }
    )


# ---------------------------------------------------------------- helpers
def compose(*args):
    return ("docker", "compose", "--env-file", str(ENV_FILE), "-p", PROJECT, "-f",
            str(COMPOSE_FILE), *args)  # fmt: skip


def configs():
    config = Config.load(ENV_FILE)
    require(config.project == PROJECT and config.port == PORTS["primary"], "wrong_repl_config")
    return config, replace(config, port=PORTS["standby"])


def load_state():
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}


def save_state(state):
    temporary = STATE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, default=str))
    temporary.chmod(0o600)
    temporary.replace(STATE_FILE)


def admin_exec(config, sql):
    with connect(config, admin=True) as conn:
        conn.execute(sql)


def admin_rows(config, sql):
    with connect(config, admin=True) as conn:
        return conn.execute(sql).fetchall()


def guard(run, service, *, state="running", networks=(NETWORK,)):
    raw = inspect(run, "container", CONTAINER[service])
    require(raw is not None, f"{service}_absent")
    observation = observe(raw)
    validate_container(observation, service, state=state, networks=networks)
    volume = inspect(run, "volume", f"{PROJECT}_{service}_data")
    require(volume is not None, f"missing_volume_{service}")
    validate_volume(volume, service)
    return observation


def in_recovery(config):
    return admin_row(config, "SELECT pg_is_in_recovery() AS r")["r"]


def wal_positions(standby_config):
    row = admin_row(
        standby_config,
        "SELECT pg_last_wal_receive_lsn()::text AS receive, "
        "pg_last_wal_replay_lsn()::text AS replay",
    )
    return row["receive"], row["replay"]


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except OSError:
        return False


def fencing_facts(run, standby_config):
    raw = inspect(run, "container", CONTAINER["primary"])
    probe = run.read(
        "probe-old-primary-from-standby",
        ("docker", "exec", CONTAINER["standby"], "pg_isready", "-h", ADDRESSES["primary"],
         "-p", "5432", "-t", "3"),
        ok=None,
    )  # fmt: skip
    receive, replay = wal_positions(standby_config)
    return {
        "old_primary_state": raw["State"]["Status"] if raw else None,
        "old_primary_networks": sorted(raw["NetworkSettings"]["Networks"] or {}) if raw else [],
        # pg_isready: 0 accepting, 1 rejecting (still reachable), 2 no response, 3 no attempt.
        "old_primary_reachable": probe.returncode in (0, 1),
        "old_primary_port_open": port_open(PORTS["primary"]),
        "standby_in_recovery": in_recovery(standby_config),
        "receive_lsn": receive,
        "replay_lsn": replay,
    }


def promote(run, standby_config, facts):
    """The only promotion path: refused unless promotion_guard returns no reason."""
    reasons = promotion_guard(facts)
    run.event("promotion-decision", refused=reasons)
    if reasons:
        return {"promoted": False, "refused": reasons}
    with connect(standby_config, admin=True) as conn:
        ok = conn.execute("SELECT pg_promote(true, 60) AS ok").fetchone()["ok"]
    return {"promoted": ok is True, "refused": []}


def timeline(config):
    name = admin_row(config, "SELECT pg_walfile_name(pg_current_wal_lsn()) AS s")["s"]
    return int(name[:8], 16)


def visible(config, ids):
    with connect(config) as conn:
        row = conn.execute(
            "SELECT count(*) AS n FROM transfers WHERE transfer_id = ANY(%s::uuid[])", (list(ids),)
        ).fetchone()
        return row["n"]


class Load:
    """Synthetic transfers until stopped. ACK only after COMMIT returned to the client."""

    def __init__(self, config, rng):
        self.config, self.rng = config, rng
        self.acks, self.uncertain = {}, []
        self.outcomes = Counter()
        self.kill_monotonic = None
        self.failures_after_kill = 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop.is_set():
            source, destination = self.rng.sample(range(1, 11), 2)
            transfer_id = str(uuid.UUID(int=self.rng.getrandbits(128), version=4))
            try:
                transfer(self.config, source, destination, self.rng.randint(1, 500), transfer_id)
                self.acks[transfer_id] = utc()
                self.outcomes["acknowledged"] += 1
                continue
            except CommitUnknown:
                self.uncertain.append(transfer_id)
                self.outcomes["commit_unknown"] += 1
            except Rejected:
                self.outcomes["rejected"] += 1
            except RolledBack:
                self.outcomes["not_committed"] += 1
            except psycopg.Error:
                self.outcomes["connection_failed"] += 1
            except Exception as error:  # recorded, never silently ends the load thread
                self.outcomes[f"other_{type(error).__name__}"] += 1
            if self.kill_monotonic is not None:
                self.failures_after_kill += 1
            time.sleep(0.05)

    def summary(self):
        return {
            "acknowledged": len(self.acks),
            "uncertain": len(self.uncertain),
            "outcomes": dict(self.outcomes),
            "failures_after_kill": self.failures_after_kill,
        }


# ---------------------------------------------------------------- commands
def cmd_status(run, args):
    out = {"state": load_state()}
    for service in SERVICES:
        raw = inspect(run, "container", CONTAINER[service])
        out[service] = raw and {
            "state": raw["State"]["Status"],
            "exit": raw["State"]["ExitCode"],
            "networks": sorted(raw["NetworkSettings"]["Networks"] or {}),
        }
        out[f"{service}_volume"] = inspect(run, "volume", f"{PROJECT}_{service}_data") is not None
    config, standby = configs()
    for service, cfg in (("primary", config), ("standby", standby)):
        if out[service] and out[service]["state"] == "running":
            out[service]["in_recovery"] = in_recovery(cfg)
    return out


def cmd_up(run, args):
    state = load_state()
    require(not state.get("failover"), "lab_failed_over_old_primary_must_not_restart")
    for service in SERVICES:
        raw = inspect(run, "container", CONTAINER[service])
        if raw:
            validate_container(observe(raw), service, state=raw["State"]["Status"])
    image = run.read("image-inspect", ("docker", "image", "inspect", IMAGE), ok=None,
                     record_output=False)  # fmt: skip
    if image.returncode != 0:
        run.mutate("build", compose("build", "primary"), timeout=900)
    run.mutate("up", compose("up", "-d", "--wait", "--wait-timeout", "300", *SERVICES), timeout=420)
    for service in SERVICES:
        guard(run, service)
    config, standby = configs()
    ids = {
        cfg_name: admin_row(cfg, "SELECT system_identifier::text AS id FROM pg_control_system()")[
            "id"
        ]
        for cfg_name, cfg in (("primary", config), ("standby", standby))
    }
    require(ids["primary"] == ids["standby"], "standby_is_not_a_copy_of_the_primary")
    require(state.get("cluster_id", ids["primary"]) == ids["primary"], "cluster_identity_changed")
    state["cluster_id"] = ids["primary"]
    save_state(state)
    roles = {"primary": in_recovery(config), "standby": in_recovery(standby)}
    require(roles == {"primary": False, "standby": True}, "unexpected_roles")
    return {"cluster_id": ids["primary"], "in_recovery": roles}


def cmd_seed(run, args):
    for service in SERVICES:
        guard(run, service)
    config, standby = configs()
    inserted = seed_accounts(config)["inserted"]
    acks = transfer_batch(config, batch_rng(args, run, "seed"), args.transfers)
    wait_for(
        lambda: visible(standby, acks) == len(acks),
        timeout=60,
        interval=0.2,
        code="seed_not_replayed",
    )
    return {
        "accounts_inserted": inserted,
        "transfers": len(acks),
        "integrity": integrity.verify(config),
    }


def cmd_repl01(run, args):
    for service in SERVICES:
        guard(run, service)
    config, standby = configs()
    out = {"roles": {"primary": in_recovery(config), "standby": in_recovery(standby)}}
    with connect(standby) as conn:
        try:
            conn.execute("UPDATE accounts SET balance_cents = balance_cents WHERE account_id = 1")
            out["standby_write_sqlstate"] = None
        except psycopg.Error as error:
            out["standby_write_sqlstate"] = error.sqlstate
    out["pg_stat_replication"] = admin_rows(
        config,
        "SELECT application_name, host(client_addr) AS client_addr, state, sync_state, "
        "sent_lsn::text, write_lsn::text, flush_lsn::text, replay_lsn::text, "
        "extract(epoch FROM write_lag)::float AS write_lag_s, "
        "extract(epoch FROM flush_lag)::float AS flush_lag_s, "
        "extract(epoch FROM replay_lag)::float AS replay_lag_s, "
        "pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)::bigint AS replay_lag_bytes "
        "FROM pg_stat_replication",
    )
    out["replication_slots"] = admin_rows(
        config, "SELECT slot_name, slot_type, active, wal_status FROM pg_replication_slots"
    )
    receiver = admin_rows(
        standby,
        "SELECT status, received_tli, written_lsn::text, flushed_lsn::text, slot_name, "
        "sender_host, sender_port FROM pg_stat_wal_receiver",
    )
    out["pg_stat_wal_receiver"] = receiver[0] if receiver else {}

    out["visibility_seconds"] = []
    rng = batch_rng(args, run, "visibility")
    for _ in range(args.transfers):
        acks = transfer_batch(config, rng, 1)
        started = time.monotonic()
        try:
            wait_for(lambda a=acks: visible(standby, a) == 1, timeout=30, interval=0.005, code="x")
            out["visibility_seconds"].append(round(time.monotonic() - started, 4))
        except PitrError:
            out["visibility_seconds"].append(None)

    lag = {}
    admin_exec(standby, "SELECT pg_wal_replay_pause()")
    try:
        wait_for(
            lambda: (
                admin_row(standby, "SELECT pg_get_wal_replay_pause_state() AS s")["s"] == "paused"
            ),
            timeout=30,
            code="replay_not_paused",
        )
        paused_acks = transfer_batch(config, batch_rng(args, run, "lag"), args.transfers)
        target = admin_row(config, "SELECT pg_current_wal_lsn()::text AS l")["l"]
        wait_for(
            lambda: lsn_bytes(wal_positions(standby)[0]) >= lsn_bytes(target),
            timeout=30,
            interval=0.1,
            code="standby_did_not_receive",
        )
        receive, replay = wal_positions(standby)
        lag = {
            "target_lsn": target,
            "receive_lsn": receive,
            "replay_lsn": replay,
            "replay_lag_bytes": lsn_bytes(receive) - lsn_bytes(replay),
            "primary_view_replay_lag_bytes": admin_row(
                config,
                "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)::bigint AS b "
                "FROM pg_stat_replication",
            )["b"],
            "paused_transfers": len(paused_acks),
            "paused_transfers_visible": visible(standby, paused_acks),
        }
    finally:
        admin_exec(standby, "SELECT pg_wal_replay_resume()")
        resumed = time.monotonic()
    try:
        wait_for(
            lambda: (
                visible(standby, paused_acks) == len(paused_acks)
                and lsn_bytes(wal_positions(standby)[1]) >= lsn_bytes(target)
            ),
            timeout=60,
            interval=0.005,
            code="no_catch_up",
        )
        lag["caught_up_seconds"] = round(time.monotonic() - resumed, 4)
    except PitrError:
        lag["caught_up_seconds"] = None
    out["lag"] = lag
    out["integrity"] = {"primary": integrity.verify(config), "standby": integrity.verify(standby)}
    out["snapshots_equal"] = snapshot(config) == snapshot(standby)
    out["evaluation"] = evaluate_repl01(out)
    return out


def cmd_repl03(run, args):
    for service in SERVICES:
        guard(run, service)
    config, standby = configs()
    facts = fencing_facts(run, standby)
    out = {"scenario": "REPL-03", "facts": facts, "promotion": promote(run, standby, facts)}
    out["standby_in_recovery_after"] = in_recovery(standby)
    try:
        transfer_batch(config, batch_rng(args, run, "after-refusal"), 1)
        out["primary_write_ok"] = True
    except (psycopg.Error, RolledBack, CommitUnknown):
        out["primary_write_ok"] = False
    out["evaluation"] = evaluate_repl03(out)
    return out


def cmd_repl02(run, args):
    state = load_state()
    require(not state.get("failover"), "lab_already_failed_over")
    for service in SERVICES:
        guard(run, service)
    config, standby = configs()
    require(integrity.verify(config)["ok"], "integrity_failed_before_repl02")
    timeline_before = timeline(config)
    load = Load(config, batch_rng(args, run, "load"))
    load.thread.start()
    time.sleep(args.load_seconds)
    events = {"decision": run.event("primary-loss-decision")}
    try:
        run.mutate("kill-primary", ("docker", "kill", "--signal", "KILL", CONTAINER["primary"]))
        load.kill_monotonic = events["killed"] = run.event("primary-killed")
        time.sleep(1.0)
    finally:
        load.stop.set()
        load.thread.join(30)
    require(not load.thread.is_alive(), "load_thread_did_not_stop")

    wait_for(
        lambda: (
            (inspect(run, "container", CONTAINER["primary"]) or {}).get("State", {}).get("Status")
            in STOPPED
        ),
        timeout=30,
        code="old_primary_not_stopped",
    )
    guard(run, "primary", state="exited")
    run.mutate(
        "fence-disconnect", ("docker", "network", "disconnect", NETWORK, CONTAINER["primary"])
    )
    guard(run, "primary", state="exited", networks=())
    events["fenced"] = run.event("fenced")

    def drained():
        receive, replay = wal_positions(standby)
        return receive is not None and lsn_bytes(replay) >= lsn_bytes(receive)

    wait_for(drained, timeout=60, interval=0.1, code="standby_replay_not_drained")
    events["drained"] = run.event("replay-drained")
    facts = fencing_facts(run, standby)
    promotion = promote(run, standby, facts)
    events["promoted"] = run.event("promoted")
    require(promotion["promoted"], "promotion_refused_or_failed")
    new_in_recovery = in_recovery(standby)
    try:
        first = transfer_batch(standby, batch_rng(args, run, "first-write"), 1)
        first_ok = True
    except (psycopg.Error, RolledBack, CommitUnknown):
        first, first_ok = {}, False
    events["validated"] = run.event("first-write-validated")

    recovered = snapshot(standby)["transfer_ids"]
    rpo = observed_rpo(load.acks, recovered, uncertain=load.uncertain)
    rpo["uncertain_present_on_new_primary"] = sorted(set(load.uncertain) & set(recovered))
    out = {
        "scenario": "REPL-02",
        "load": load.summary(),
        "fencing_facts_at_promotion": facts,
        "promotion": promotion,
        "new_primary_in_recovery": new_in_recovery,
        "timeline": {"before": timeline_before, "after": timeline(standby)},
        "first_write_ok": first_ok,
        "first_write_ids": sorted(first),
        "integrity": integrity.verify(standby),
        "after": fencing_facts(run, standby),
        "rpo": rpo,
        "rto": {
            "kill_to_fenced_seconds": round(events["fenced"] - events["killed"], 4),
            "fenced_to_drained_seconds": round(events["drained"] - events["fenced"], 4),
            "drained_to_promoted_seconds": round(events["promoted"] - events["drained"], 4),
            "promoted_to_first_write_seconds": round(events["validated"] - events["promoted"], 4),
            "total_rto_seconds": round(events["validated"] - events["decision"], 4),
            "interpretation": "controller-driven: failure detection time is not included",
        },
    }
    out["evaluation"] = evaluate_repl02(out)
    state["failover"] = {
        "at": utc(),
        "run": run.id,
        "new_primary": "standby",
        "timeline": out["timeline"]["after"],
        "old_primary": "killed, disconnected; must not be restarted (reprovision or pg_rewind)",
    }
    save_state(state)
    return out


def cmd_down(run, args):
    run.mutate("stop", compose("stop", *SERVICES), timeout=300)
    return {"stopped": True}


def cmd_reset(run, args):
    for service in SERVICES:
        raw = inspect(run, "container", CONTAINER[service])
        if raw:
            obs = observe(raw)
            validate_container(obs, service, state=obs["state"], networks=tuple(obs["networks"]))
    volumes = []
    for service in SERVICES:
        raw = inspect(run, "volume", f"{PROJECT}_{service}_data")
        if raw:
            validate_volume(raw, service)
            volumes.append(raw["Name"])
    run.mutate("remove-containers", compose("rm", "-s", "-f", *SERVICES), timeout=300)
    for name in volumes:
        run.mutate(f"remove-volume-{name}", ("docker", "volume", "rm", name))
    network = inspect(run, "network", NETWORK)
    if network:
        labels = network.get("Labels") or {}
        require(labels.get("com.docker.compose.project") == PROJECT, "foreign_network")
        run.mutate("remove-network", ("docker", "network", "rm", NETWORK))
    if STATE_FILE.exists():
        (run.dir / "previous-state.json").write_text(STATE_FILE.read_text())
        STATE_FILE.unlink()
    return {"removed_volumes": volumes, "network_removed": bool(network)}


COMMANDS = {
    "status": cmd_status,
    "up": cmd_up,
    "seed": cmd_seed,
    "repl01": cmd_repl01,
    "repl03": cmd_repl03,
    "repl02": cmd_repl02,
    "down": cmd_down,
    "reset": cmd_reset,
}


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=sorted(COMMANDS))
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm", default="")
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--transfers", type=int, default=5, choices=range(1, 51))
    parser.add_argument("--load-seconds", type=float, default=3.0)
    args = parser.parse_args(argv)
    if not 0.5 <= args.load_seconds <= 30:
        parser.error("--load-seconds must be between 0.5 and 30")
    return args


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
    run = Run(args.command, execute=args.command in MUTATING, runs=RUNS)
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
