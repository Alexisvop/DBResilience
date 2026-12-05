import json
from unittest.mock import MagicMock
from uuid import UUID

import psycopg
import pytest

from dbresilience import cli, transfers
from dbresilience.transfers import CommitUnknown, Rejected, RolledBack

KEY = UUID("12345678-1234-5678-1234-567812345678")


def fake_connection(
    monkeypatch, commit_error=None, write_error=None, balances=(100, 50), existing=None
):
    conn = MagicMock()

    def execute(query, params=None):
        cursor = MagicMock()
        if query.startswith("SELECT * FROM transfers"):
            cursor.fetchone.return_value = existing
        if "FOR UPDATE" in query:
            cursor.fetchall.return_value = [
                {"account_id": 1, "balance_cents": balances[0]},
                {"account_id": 2, "balance_cents": balances[1]},
            ]
        if query.startswith("INSERT INTO transfers"):
            cursor.fetchone.return_value = {"transfer_id": KEY}
        if query.startswith("INSERT INTO ledger") and write_error:
            raise write_error
        if query == "COMMIT" and commit_error:
            raise commit_error
        return cursor

    conn.execute.side_effect = execute
    monkeypatch.setattr(transfers, "connect", lambda _: conn)
    return conn


@pytest.mark.parametrize(
    "error",
    [
        psycopg.OperationalError("private diagnostic"),
        psycopg.InterfaceError("private diagnostic"),
        psycopg.errors.StatementCompletionUnknown("private diagnostic"),
        psycopg.errors.TransactionResolutionUnknown("private diagnostic"),
        psycopg.errors.TransactionRollback("unspecialized class 40"),
        KeyboardInterrupt(),
    ],
    ids=["no_sqlstate", "interface", "40003", "08007", "40000_conservative", "interrupt"],
)
def test_lost_commit_ack_is_unknown_and_never_reported_as_rollback(monkeypatch, error):
    conn = fake_connection(monkeypatch, commit_error=error)
    with pytest.raises(CommitUnknown, match=str(KEY)):
        transfers.transfer(None, 1, 2, 10, KEY)
    queries = [call.args[0] for call in conn.execute.call_args_list]
    assert "ROLLBACK" not in queries
    assert queries.count("COMMIT") == queries.count("BEGIN ISOLATION LEVEL READ COMMITTED") == 1
    assert sum(q.startswith("UPDATE accounts") for q in queries) == 1
    conn.close.assert_called_once()


def test_exception_before_commit_rolls_back(monkeypatch):
    conn = fake_connection(monkeypatch, write_error=RuntimeError("simulated local failure"))
    with pytest.raises(RolledBack):
        transfers.transfer(None, 1, 2, 10, KEY)
    queries = [call.args[0] for call in conn.execute.call_args_list]
    assert "ROLLBACK" in queries and "COMMIT" not in queries


@pytest.mark.parametrize(
    "error",
    [
        psycopg.errors.CheckViolation("private diagnostic"),
        psycopg.errors.SerializationFailure("private diagnostic"),
        psycopg.errors.DeadlockDetected("private diagnostic"),
    ],
    ids=["23514", "40001", "40P01"],
)
def test_server_commit_rejection_is_not_unknown(monkeypatch, error):
    conn = fake_connection(monkeypatch, commit_error=error)
    with pytest.raises(RolledBack):
        transfers.transfer(None, 1, 2, 10, KEY)
    assert conn.execute.call_args.args[0] == "ROLLBACK"


def test_success_waits_for_commit(monkeypatch):
    conn = fake_connection(monkeypatch)
    assert transfers.transfer(None, 1, 2, 10, KEY)["replayed"] is False
    assert conn.execute.call_args.args[0] == "COMMIT"


@pytest.mark.parametrize(
    "balances,amount,message",
    [
        ((100, 50), 101, "Insufficient"),
        ((100, transfers.MAX_BIGINT), 1, "overflow"),
    ],
)
def test_money_invariants_reject_before_writing(monkeypatch, balances, amount, message):
    conn = fake_connection(monkeypatch, balances=balances)
    with pytest.raises(Rejected, match=message):
        transfers.transfer(None, 1, 2, amount, KEY)
    queries = [call.args[0] for call in conn.execute.call_args_list]
    assert "ROLLBACK" in queries and "COMMIT" not in queries
    assert not any(query.startswith(("UPDATE", "INSERT")) for query in queries)


@pytest.mark.parametrize(
    "error,code,outcome",
    [
        (Rejected("Insufficient funds."), 2, "rejected"),
        (CommitUnknown(f"Reconcile {KEY}"), 3, "unknown"),
        (RolledBack("Aborted before COMMIT."), 4, "rolled_back"),
        (psycopg.OperationalError("secret DSN/password"), 5, "database_error"),
    ],
)
def test_cli_exit_codes_and_redaction(monkeypatch, capsys, error, code, outcome):
    monkeypatch.setattr(cli.Config, "load", lambda: None)
    monkeypatch.setattr(cli, "transfer", MagicMock(side_effect=error))
    assert cli.main(["transfer", "1", "2", "10", str(KEY)]) == code
    output = capsys.readouterr()
    assert outcome in output.err and "secret" not in output.err
    assert not output.out


@pytest.mark.parametrize("error", [KeyboardInterrupt(), SystemExit(17)])
def test_process_control_before_commit_rolls_back_and_propagates(monkeypatch, error):
    conn = fake_connection(monkeypatch, write_error=error)
    with pytest.raises(type(error)):
        transfers.transfer(None, 1, 2, 10, KEY)
    queries = [call.args[0] for call in conn.execute.call_args_list]
    assert "ROLLBACK" in queries and "COMMIT" not in queries
    conn.close.assert_called_once()


def test_system_exit_during_commit_is_not_swallowed(monkeypatch):
    conn = fake_connection(monkeypatch, commit_error=SystemExit(17))
    with pytest.raises(SystemExit) as error:
        transfers.transfer(None, 1, 2, 10, KEY)
    assert error.value.code == 17
    assert "ROLLBACK" not in [call.args[0] for call in conn.execute.call_args_list]
    conn.close.assert_called_once()


def test_cli_commit_interrupt_preserves_uuid_and_reconciliation(monkeypatch, capsys):
    fake_connection(monkeypatch, commit_error=KeyboardInterrupt())
    monkeypatch.setattr(cli.Config, "load", lambda: None)
    assert cli.main(["transfer", "1", "2", "10", str(KEY)]) == 3
    output = capsys.readouterr()
    message = json.loads(output.err)
    assert not output.out
    assert message["outcome"] == "unknown" and message["transfer_id"] == str(KEY)
    assert "same UUID and identical parameters" in message["message"]


def test_simulated_lost_ack_can_be_inspected_and_replayed_without_new_writes(monkeypatch, capsys):
    # This in-memory record models a commit with a lost ACK; no PostgreSQL commit is claimed.
    record = {
        "transfer_id": KEY,
        "from_account": 1,
        "to_account": 2,
        "amount_cents": 10,
        "state": "confirmed",
    }
    persisted = {}
    first = fake_connection(monkeypatch)
    execute = first.execute.side_effect

    def simulated_commit(query, params=None):
        if query == "COMMIT":
            persisted[KEY] = record.copy()
            raise psycopg.OperationalError("simulated ACK loss")
        return execute(query, params)

    first.execute.side_effect = simulated_commit
    with pytest.raises(CommitUnknown, match=str(KEY)):
        transfers.transfer(None, 1, 2, 10, KEY)
    assert len(persisted) == 1
    second = fake_connection(monkeypatch, existing=persisted[KEY])
    second.__enter__.return_value = second
    monkeypatch.setattr(cli.Config, "load", lambda: None)
    monkeypatch.setattr(cli, "connect", lambda _: second)
    assert cli.main(["inspect-transfer", str(KEY)]) == 0
    assert json.loads(capsys.readouterr().out)["transfer_id"] == str(KEY)
    assert transfers.transfer(None, 1, 2, 10, KEY)["replayed"]
    assert not any(
        call.args[0].startswith(("UPDATE", "INSERT")) for call in second.execute.call_args_list
    )
    assert len(persisted) == 1
