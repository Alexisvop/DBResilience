"""Replication controller guards and evaluations with synthetic observations; no Docker/SQL."""

import argparse
import json
import re
from pathlib import Path

import psycopg
import pytest

from dbresilience import replication as repl
from dbresilience.backup_safety import BackupSafetyError
from dbresilience.transfers import CommitUnknown

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = (ROOT / "compose.repl.yaml").read_text()
INFRA = ROOT / "infra/replication"


def raw_container(service="primary", *, state="running", networks=None, port=None, mounts=None):
    labels = repl.LABELS | {
        "com.docker.compose.project": repl.PROJECT,
        "com.docker.compose.service": service,
        "org.dbresilience.role": service,
    }
    return {
        "Name": f"/{repl.CONTAINER[service]}",
        "Config": {"Image": repl.IMAGE, "Labels": labels},
        "HostConfig": {
            "Privileged": False,
            "PortBindings": {
                "5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(port or repl.PORTS[service])}]
            },
        },
        "NetworkSettings": {"Networks": {n: {} for n in (networks or [repl.NETWORK])}},
        "State": {"Status": state},
        "Mounts": mounts
        or [
            {
                "Type": "volume",
                "Name": f"{repl.PROJECT}_{service}_data",
                "Destination": "/var/lib/postgresql",
                "RW": True,
            }
        ],
    }


def test_valid_containers_and_fenced_primary_pass():
    for service in repl.SERVICES:
        repl.validate_container(repl.observe(raw_container(service)), service, state="running")
    fenced = raw_container(state="exited", networks=[])
    fenced["NetworkSettings"]["Networks"] = {}
    repl.validate_container(repl.observe(fenced), "primary", state="exited", networks=())


@pytest.mark.parametrize(
    "change,code",
    [
        ({"port": 5432}, "unsafe_ports"),
        ({"networks": [repl.NETWORK, "bridge"]}, "unexpected_networks"),
        ({"state": "exited"}, "unexpected_container_state"),
        (
            {"mounts": [{"Type": "bind", "Source": "/", "Destination": "/host", "RW": True}]},
            "unapproved_mounts",
        ),
    ],
)
def test_unsafe_containers_are_refused(change, code):
    with pytest.raises(BackupSafetyError, match=code):
        repl.validate_container(repl.observe(raw_container(**change)), "primary", state="running")


def test_foreign_labels_and_volumes_are_refused():
    raw = raw_container()
    raw["Config"]["Labels"]["com.docker.compose.project"] = "dbresilience_pitr"
    with pytest.raises(BackupSafetyError, match="incorrect_labels"):
        repl.validate_container(repl.observe(raw), "primary", state="running")
    volume = {
        "Name": f"{repl.PROJECT}_primary_data",
        "Driver": "local",
        "Labels": repl.LABELS
        | {
            "com.docker.compose.project": "dbresilience_lab",
            "com.docker.compose.volume": "primary_data",
            "org.dbresilience.role": "primary",
        },
    }
    with pytest.raises(BackupSafetyError, match="incorrect_volume_labels"):
        repl.validate_volume(volume, "primary")


def test_lsn_arithmetic():
    assert repl.lsn_bytes("0/5000158") == 0x5000158
    assert repl.lsn_bytes("1/0") - repl.lsn_bytes("0/FFFFFFFF") == 1


SAFE = {
    "old_primary_state": "exited",
    "old_primary_networks": [],
    "old_primary_reachable": False,
    "old_primary_port_open": False,
    "standby_in_recovery": True,
    "receive_lsn": "0/7000000",
    "replay_lsn": "0/7000000",
}


def test_promotion_guard_allows_only_a_fenced_and_drained_standby():
    assert repl.promotion_guard(SAFE) == []
    running = SAFE | {
        "old_primary_state": "running",
        "old_primary_networks": [repl.NETWORK],
        "old_primary_reachable": True,
        "old_primary_port_open": True,
    }
    assert repl.promotion_guard(running) == [
        "old_primary_running",
        "old_primary_not_isolated",
        "old_primary_reachable",
        "old_primary_port_open",
    ]


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"old_primary_state": "restarting"}, "old_primary_running"),
        ({"old_primary_state": None}, "old_primary_running"),
        ({"old_primary_networks": [repl.NETWORK]}, "old_primary_not_isolated"),
        ({"old_primary_reachable": None}, "old_primary_reachable"),
        ({"old_primary_port_open": True}, "old_primary_port_open"),
        ({"standby_in_recovery": False}, "standby_not_in_recovery"),
        ({"replay_lsn": "0/6FFFFFF"}, "replay_behind_received"),
        ({"receive_lsn": None}, "replay_behind_received"),
    ],
)
def test_each_unsafe_fact_refuses_promotion(change, reason):
    assert reason in repl.promotion_guard(SAFE | change)


class FakeRun:
    def __init__(self):
        self.events = []

    def event(self, name, **data):
        self.events.append((name, data))
        return 0.0


def test_refused_promotion_never_connects(monkeypatch):
    monkeypatch.setattr(repl, "connect", lambda *a, **k: pytest.fail("connected"))
    run = FakeRun()
    result = repl.promote(run, None, SAFE | {"old_primary_state": "running"})
    assert result == {"promoted": False, "refused": ["old_primary_running"]}
    assert run.events == [("promotion-decision", {"refused": ["old_primary_running"]})]


def test_up_refuses_after_failover(monkeypatch):
    monkeypatch.setattr(repl, "load_state", lambda: {"failover": {"timeline": 2}})
    with pytest.raises(BackupSafetyError, match="old_primary_must_not_restart"):
        repl.cmd_up(None, None)


def test_repl02_refuses_a_second_failover(monkeypatch):
    monkeypatch.setattr(repl, "load_state", lambda: {"failover": {"timeline": 2}})
    with pytest.raises(BackupSafetyError, match="lab_already_failed_over"):
        repl.cmd_repl02(None, None)


def test_dry_run_and_confirmation(capsys, monkeypatch):
    assert repl.main(["repl02"]) == 0
    assert any("DESTRUCTIVE" in s for s in json.loads(capsys.readouterr().out)["plan"])
    monkeypatch.setattr(repl, "Run", lambda *a, **k: pytest.fail("run created"))
    assert repl.main(["reset", "--execute", "--confirm", "dbresilience_pitr"]) == 2
    assert "confirmation_must_name_the_project" in capsys.readouterr().err
    assert repl.MUTATING == set(repl.COMMANDS) - {"status"}


def test_load_classifies_outcomes(monkeypatch):
    outcomes = iter(
        [None, CommitUnknown("x"), psycopg.OperationalError("x"), RuntimeError("x"), None]
    )
    load = repl.Load(None, __import__("random").Random(1))

    def fake_transfer(*args):
        try:
            outcome = next(outcomes)
        except StopIteration:
            load.stop.set()
            raise psycopg.OperationalError("down") from None
        if outcome is not None:
            raise outcome

    monkeypatch.setattr(repl, "transfer", fake_transfer)
    monkeypatch.setattr(repl.time, "sleep", lambda s: None)
    load._run()
    summary = load.summary()
    assert summary["acknowledged"] == 2 and summary["uncertain"] == 1
    assert summary["outcomes"]["connection_failed"] == 2
    assert summary["outcomes"]["other_RuntimeError"] == 1
    assert all(stamp.endswith("Z") for stamp in load.acks.values())


def outcome01(**change):
    base = {
        "roles": {"primary": False, "standby": True},
        "standby_write_sqlstate": "25006",
        "pg_stat_replication": [
            {"state": "streaming", "sync_state": "async", "client_addr": "172.30.4.3"}
        ],
        "pg_stat_wal_receiver": {"status": "streaming"},
        "replication_slots": [{"active": True}],
        "visibility_seconds": [0.01, 0.02],
        "lag": {"replay_lag_bytes": 1024, "paused_transfers_visible": 0, "caught_up_seconds": 0.1},
        "integrity": {"primary": {"ok": True}, "standby": {"ok": True}},
        "snapshots_equal": True,
    }
    return base | change


def test_sender_query_strips_the_inet_mask():
    source = Path(repl.__file__).read_text()
    assert "host(client_addr) AS client_addr" in source


def test_repl01_evaluation():
    assert repl.evaluate_repl01(outcome01())["status"] == "passed"
    for change in (
        {"standby_write_sqlstate": None},
        {"pg_stat_replication": []},
        {"lag": {"replay_lag_bytes": 0, "paused_transfers_visible": 0, "caught_up_seconds": 0.1}},
        {"visibility_seconds": [0.01, None]},
        {"snapshots_equal": False},
        # inet::text keeps the mask; the query must use host(client_addr).
        {
            "pg_stat_replication": [
                {"state": "streaming", "sync_state": "async", "client_addr": "172.30.4.3/32"}
            ]
        },
    ):
        assert repl.evaluate_repl01(outcome01(**change))["status"] == "failed", change


def outcome02(**change):
    after = SAFE | {"standby_in_recovery": False}
    base = {
        "load": {"acknowledged": 50, "failures_after_kill": 3},
        "promotion": {"promoted": True, "refused": []},
        "new_primary_in_recovery": False,
        "timeline": {"before": 1, "after": 2},
        "first_write_ok": True,
        "integrity": {"ok": True},
        "after": after,
    }
    return base | change


def test_repl02_evaluation_requires_fencing_and_a_single_writer():
    assert repl.evaluate_repl02(outcome02())["status"] == "passed"
    for change in (
        {"promotion": {"promoted": False, "refused": ["old_primary_running"]}},
        {"timeline": {"before": 1, "after": 1}},
        {"after": SAFE | {"old_primary_reachable": True}},
        {"load": {"acknowledged": 50, "failures_after_kill": 0}},
    ):
        assert repl.evaluate_repl02(outcome02(**change))["status"] == "failed", change


def test_repl03_evaluation():
    ok = {
        "promotion": {"promoted": False, "refused": ["old_primary_running"]},
        "standby_in_recovery_after": True,
        "primary_write_ok": True,
    }
    assert repl.evaluate_repl03(ok)["status"] == "passed"
    promoted = ok | {"promotion": {"promoted": True, "refused": []}}
    assert repl.evaluate_repl03(promoted)["status"] == "failed"


# ---------------------------------------------------------------- static infrastructure
def test_compose_identity_matches_the_controller():
    assert re.search(rf"^name: {repl.PROJECT}$", COMPOSE, re.M)
    assert f"x-image: &repl-image {repl.IMAGE}" in COMPOSE
    for service in repl.SERVICES:
        assert f'ports: ["127.0.0.1:{repl.PORTS[service]}:5432"]' in COMPOSE
        assert f"ipv4_address: {repl.ADDRESSES[service]}" in COMPOSE
    assert "subnet: 172.30.4.0/28" in COMPOSE
    assert "docker.sock" not in COMPOSE and "privileged" not in COMPOSE
    mounts = re.findall(r"^\s+- ([^\s:]+):(/[^\s]*)$", COMPOSE, re.M)
    assert sorted(mounts) == [
        ("primary_data", "/var/lib/postgresql"),
        ("standby_data", "/var/lib/postgresql"),
    ]


def test_replication_is_limited_to_the_standby_address():
    rows = [
        line.split()
        for line in (INFRA / "pg_hba.conf").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    replication = [row for row in rows if row[1] == "replication"]
    assert replication == [
        ["host", "replication", "replicator", f"{repl.ADDRESSES['standby']}/32", "scram-sha-256"],
        ["host", "replication", "all", "all", "reject"],
    ]
    assert ["host", "all", "replicator", "all", "reject"] in rows
    assert not any("trust" in row for row in rows)


def test_roles_and_asynchronous_configuration():
    init = (INFRA / "init-primary.sh").read_text()
    assert "CREATE ROLE replicator LOGIN REPLICATION" in init
    assert "NOREPLICATION" in init.split("CREATE ROLE dbresilience_app", 1)[1].split(";")[0]
    conf = (INFRA / "postgresql.conf").read_text()
    assert re.search(r"^synchronous_standby_names = ''$", conf, re.M)
    assert re.search(r"^wal_level = replica$", conf, re.M)
    assert re.search(r"^hot_standby = on$", conf, re.M)


def test_standby_never_initializes_and_keeps_the_password_out_of_pgdata():
    entry = (INFRA / "standby-entrypoint.sh").read_text()
    code = [line for line in entry.splitlines() if not line.lstrip().startswith("#")]
    assert not any("initdb" in line for line in code)
    assert "refusing non-empty PGDATA" in entry
    assert "--create-slot --slot=standby1" in entry
    conninfo = re.search(r"^primary_conninfo = '(.+)'$", entry, re.M).group(1)
    assert "passfile=" in conninfo and "password=" not in conninfo
    assert "set -x" not in entry and "umask 077" in entry
    dockerfile = (INFRA / "Dockerfile").read_text()
    assert re.search(r"^FROM postgres:18\.6-bookworm@sha256:[0-9a-f]{64}$", dockerfile, re.M)


def test_parse_bounds_load_duration():
    with pytest.raises(SystemExit):
        repl.parse(["repl02", "--load-seconds", "120"])
    assert isinstance(repl.parse(["status"]), argparse.Namespace)
