import copy
import json
from unittest.mock import MagicMock

import pytest

from dbresilience import experiment_evidence as evidence
from dbresilience import experiments, wal
from dbresilience.config import ConfigurationError


def states():
    before = {
        "accounts": [
            {"account_id": 1, "balance_cents": 100},
            {"account_id": 2, "balance_cents": 100},
        ],
        "transfers": [],
        "ledger_entries": [],
    }
    item = {"transfer_id": "x", "from_account": 1, "to_account": 2, "amount_cents": 10}
    after = {
        "accounts": [
            {"account_id": 1, "balance_cents": 90},
            {"account_id": 2, "balance_cents": 110},
        ],
        "transfers": [{**item, "state": "confirmed"}],
        "ledger_entries": [
            {"transfer_id": "x", "account_id": 1, "delta_cents": -10},
            {"transfer_id": "x", "account_id": 2, "delta_cents": 10},
        ],
    }
    return before, after, item


def test_reference_model_accepts_exact_transfer():
    before, after, item = states()
    evidence.check_extension(before, after, [item])


@pytest.mark.parametrize(
    "violation",
    ["credit", "debit", "amount", "swapped", "balances", "negative", "extra", "duplicate_ack"],
)
def test_reference_model_rejects_independent_violations(violation):
    before, after, item = states()
    acknowledged = [item]
    if violation == "credit":
        after["ledger_entries"].pop(1)
    elif violation == "debit":
        after["ledger_entries"].pop(0)
    elif violation == "amount":
        after["ledger_entries"][0]["delta_cents"] = -9
    elif violation == "swapped":
        after["transfers"][0]["from_account"] = 2
    elif violation in {"balances", "negative"}:
        delta = 1 if violation == "balances" else 1000
        after["accounts"][0]["balance_cents"] -= delta
        after["accounts"][1]["balance_cents"] += delta
    elif violation == "extra":
        after["transfers"].append({**item, "transfer_id": "extra"})
    else:
        acknowledged.append(item)
    with pytest.raises(ConfigurationError):
        evidence.check_extension(before, after, acknowledged)


def test_old_confirmed_rows_must_remain_exact():
    _, before, _ = states()
    after = copy.deepcopy(before)
    after["transfers"][0]["state"] = "other"
    with pytest.raises(ConfigurationError):
        evidence.check_extension(before, after, [])


def test_lsn_arithmetic_handles_segment_boundary():
    assert wal.lsn_number("1/0") - wal.lsn_number("0/FFFFFFFF") == 1


@pytest.mark.parametrize(
    "version,recovery,missing",
    [(170006, False, False), (180006, True, False), (180006, False, True)],
)
def test_wal_inspector_rejects_incompatible_or_missing_configuration(
    monkeypatch, version, recovery, missing
):
    conn = MagicMock()
    conn.__enter__.return_value = conn

    def query(sql, params=None):
        cursor = MagicMock()
        if "version()" in sql:
            cursor.fetchone.return_value = {"version_number": version, "in_recovery": recovery}
        elif "pg_current_wal_lsn" in sql:
            cursor.fetchone.return_value = {"write_lsn": "0/1"}
        cursor.fetchall.return_value = [] if missing else [{"name": s} for s in wal.SETTINGS]
        return cursor

    conn.execute.side_effect = query
    monkeypatch.setattr(wal, "connect", lambda *a, **kw: conn)
    monkeypatch.setattr(wal, "verify_target", lambda c: {})
    with pytest.raises(ConfigurationError):
        wal.inspect_wal(None)


def test_wal_queries_are_read_only_and_use_required_pg18_views(monkeypatch):
    conn = MagicMock()
    conn.__enter__.return_value = conn
    queries = []

    def query(sql, params=None):
        queries.append(sql)
        cursor = MagicMock()
        cursor.fetchone.return_value = {
            "version_number": 180006,
            "in_recovery": False,
            "write_lsn": "0/1",
        }
        cursor.fetchall.return_value = [{"name": s} for s in wal.SETTINGS]
        return cursor

    conn.execute.side_effect = query
    monkeypatch.setattr(wal, "connect", lambda *a, **kw: conn)
    monkeypatch.setattr(wal, "verify_target", lambda c: {})
    result = wal.inspect_wal(None)
    assert set(result) >= {"pg_stat_wal", "pg_stat_checkpointer", "pg_control_checkpoint"}
    assert all(sql.startswith("SELECT ") or sql == "SET TRANSACTION READ ONLY" for sql in queries)


def test_record_status_and_exclusive_artifacts(monkeypatch, tmp_path):
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    (tmp_path / "compose.phase2.yaml").write_text("test")
    monkeypatch.setattr(evidence, "run_command", lambda *a, **kw: MagicMock(stdout="abc"))
    record = evidence.Record("test", tmp_path)
    record.event("started")
    with pytest.raises(FileExistsError):
        record.save("initial.json", {})
    with pytest.raises(ConfigurationError):
        record.finish("NOT_A_STATUS")
    record.finish("inconclusive")
    assert json.loads((record.folder / "result.json").read_text())["status"] == "inconclusive"
    assert "sha256.json" not in json.loads((record.folder / "sha256.json").read_text())


@pytest.mark.parametrize(
    "execute,container,cluster", [(False, "a", "1"), (True, "b", "1"), (True, "a", "2")]
)
def test_crash_scenarios_refuse_missing_opt_in_or_wrong_identity(
    monkeypatch, execute, container, cluster
):
    monkeypatch.setattr(
        experiments, "verify_target", lambda c: {"container_id": "a", "cluster_identifier": "1"}
    )
    monkeypatch.setattr(experiments, "Record", lambda *a: pytest.fail("Scenario started"))
    with pytest.raises(ConfigurationError):
        experiments.run_scenario(
            None, "CR-02", ".", execute=execute, container=container, cluster=cluster
        )


def test_client_barrier_requires_uncommitted_writes_and_no_commit():
    with pytest.raises(ConfigurationError):
        experiments.assert_open(None, {"commit_sent": True, "uncommitted_ledger_entries": 2})


def test_wait_does_not_turn_timeout_into_success():
    with pytest.raises(TimeoutError):
        experiments.wait_until(lambda: False, timeout=0)
