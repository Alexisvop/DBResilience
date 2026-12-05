from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from time import monotonic
from uuid import UUID

import psycopg
import pytest

from dbresilience import transfers
from dbresilience.database import connect, seed
from dbresilience.integrity import verify
from dbresilience.transfers import MAX_BIGINT, Rejected, RolledBack, transfer

pytestmark = pytest.mark.integration
KEY = UUID("10000000-0000-0000-0000-000000000001")


def snapshot(config):
    with connect(config) as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return {
            table: conn.execute(f"SELECT * FROM lab.{table} ORDER BY 1, 2").fetchall()
            for table in ("accounts", "transfers", "ledger_entries")
        }


def test_tx01_success(db):
    result = transfer(db, 1, 2, 12345, KEY)
    state = snapshot(db)
    assert result["state"] == "confirmed" and not result["replayed"]
    assert [a["balance_cents"] for a in state["accounts"][:2]] == [87655, 112345]
    assert len(state["transfers"]) == 1 and len(state["ledger_entries"]) == 2
    assert sum(e["delta_cents"] for e in state["ledger_entries"]) == 0
    report = verify(db)
    assert report["ok"] and report["total_cents"] == 1000000
    print("TX-01: balances=87655,112345; total=1000000; transfers=1; ledger=2; integrity=OK")


def test_tx02_insufficient_funds(db):
    before = snapshot(db)
    with pytest.raises(Rejected, match="Insufficient"):
        transfer(db, 1, 2, 100001, KEY)
    assert snapshot(db) == before
    print("TX-02: rejected; full database snapshot unchanged")


def test_tx03_exception_before_commit(db, monkeypatch):
    before = snapshot(db)
    original_connect = transfers.connect

    class FailingConnection:
        def __init__(self, conn):
            self.conn = conn

        def execute(self, query, params=None):
            if query.startswith("INSERT INTO ledger_entries"):
                raise RuntimeError("Deterministic exception after balances and transfer writes")
            return self.conn.execute(query, params)

        def close(self):
            self.conn.close()

    monkeypatch.setattr(
        transfers, "connect", lambda config: FailingConnection(original_connect(config))
    )
    with pytest.raises(RolledBack, match="before COMMIT"):
        transfer(db, 1, 2, 100, KEY)
    assert snapshot(db) == before
    print("TX-03: exception after writes; rollback; full database snapshot unchanged")


def test_tx04_idempotency_and_conflicting_reuse(db):
    transfer(db, 1, 2, 500, KEY)
    before = snapshot(db)
    assert transfer(db, 1, 2, 500, KEY)["replayed"]
    for parameters in [(1, 2, 501), (2, 1, 500), (1, 3, 500)]:
        with pytest.raises(Rejected, match="conflict"):
            transfer(db, *parameters, KEY)
    assert snapshot(db) == before
    print(
        "TX-04: identical retry replayed; changed amount/direction/destination rejected; one debit"
    )


def parallel_requests(config, requests):
    barrier = Barrier(len(requests), timeout=15)

    def run(request):
        barrier.wait()
        try:
            return transfer(config, *request)
        except Rejected as exc:
            return exc

    with ThreadPoolExecutor(max_workers=len(requests)) as pool:
        return list(pool.map(run, requests))


def test_tx05_concurrent_double_spend(db):
    requests = [(1, 2 + n % 8, 30000, UUID(int=n + 100)) for n in range(8)]
    results = parallel_requests(db, requests)
    assert sum(isinstance(r, dict) for r in results) == 3
    assert sum(isinstance(r, Rejected) for r in results) == 5
    assert snapshot(db)["accounts"][0]["balance_cents"] == 10000
    assert verify(db)["ok"]
    print(
        "TX-05 double-spend: 8 concurrent requests; 3 commits; 5 rejections; "
        "source=10000; integrity=OK"
    )


def test_tx05_opposite_direction_lock_order(db):
    requests = [
        (1, 2, 100, UUID(int=n + 200)) if n % 2 else (2, 1, 100, UUID(int=n + 200))
        for n in range(8)
    ]
    assert all(isinstance(r, dict) for r in parallel_requests(db, requests))
    state = snapshot(db)
    assert [a["balance_cents"] for a in state["accounts"][:2]] == [100000, 100000]
    assert len(state["transfers"]) == 8 and len(state["ledger_entries"]) == 16
    assert {t["transfer_id"] for t in state["transfers"]} == {r[3] for r in requests}
    assert {
        (e["transfer_id"], e["account_id"], e["delta_cents"]) for e in state["ledger_entries"]
    } == {
        (key, account, delta)
        for source, dest, amount, key in requests
        for account, delta in ((source, -amount), (dest, amount))
    }
    assert verify(db)["ok"]
    print("TX-05 opposite directions: 8 commits; balances=100000,100000; integrity=OK")


def test_tx05_transfer_waits_for_account_row_lock(db, monkeypatch):
    original = transfers.connect
    ready = Event()
    backend = []

    def observed_connect(config):
        conn = original(config)
        backend.append(conn.info.backend_pid)
        ready.set()
        return conn

    monkeypatch.setattr(transfers, "connect", observed_connect)
    with connect(db, admin=True) as holder, connect(db, admin=True) as observer:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with holder.transaction():
                holder.execute("SELECT account_id FROM accounts WHERE account_id=1 FOR UPDATE")
                future = pool.submit(transfer, db, 1, 2, 90000, KEY)
                assert ready.wait(timeout=10)
                deadline = monotonic() + 10
                waiting = False
                while monotonic() < deadline:
                    activity = observer.execute(
                        "SELECT wait_event_type FROM pg_stat_activity WHERE pid=%s", (backend[0],)
                    ).fetchone()
                    if activity and activity["wait_event_type"] == "Lock":
                        waiting = True
                        break
                assert waiting and not future.done()
            assert future.result(timeout=15)["state"] == "confirmed"
    assert snapshot(db)["accounts"][0]["balance_cents"] == 10000
    assert verify(db)["ok"]
    print("TX-05 row lock: observed PostgreSQL Lock wait; transfer completed after lock release")


def test_concurrent_same_uuid(db):
    results = parallel_requests(db, [(1, 2, 1000, KEY)] * 8)
    assert sum(not r["replayed"] for r in results) == 1
    assert len(snapshot(db)["transfers"]) == 1 and verify(db)["ok"]


def test_concurrent_conflicting_uuid(db):
    results = parallel_requests(db, [(1, 2, 1000 + n, KEY) for n in range(8)])
    assert sum(isinstance(r, dict) for r in results) == 1
    assert sum(isinstance(r, Rejected) for r in results) == 7
    assert len(snapshot(db)["ledger_entries"]) == 2 and verify(db)["ok"]


@pytest.mark.parametrize(
    "source,destination,amount",
    [
        (999, 2, 10),
        (1, 999, 10),
        (1, 1, 10),
        (0, 2, 10),
        (1, 2, 0),
        (1, 2, -1),
    ],
)
def test_invalid_transfer_changes_nothing(db, source, destination, amount):
    before = snapshot(db)
    with pytest.raises(Rejected):
        transfer(db, source, destination, amount, KEY)
    assert snapshot(db) == before


def test_overflow_is_rejected(db):
    with connect(db, admin=True) as conn:
        conn.execute(
            "UPDATE accounts SET balance_cents=%s, initial_balance_cents=%s WHERE account_id=2",
            (MAX_BIGINT, MAX_BIGINT),
        )
    before = snapshot(db)
    with pytest.raises(Rejected, match="overflow"):
        transfer(db, 1, 2, 1, KEY)
    assert snapshot(db) == before and verify(db)["ok"]


def test_seed_is_repeatable_without_resetting_transfers(db):
    before = snapshot(db)
    assert seed(db) == {"inserted": 0}
    assert snapshot(db) == before
    transfer(db, 1, 2, 100, KEY)
    before = snapshot(db)
    assert seed(db) == {"inserted": 0}
    assert snapshot(db) == before and verify(db)["ok"]


@pytest.mark.parametrize(
    "statement",
    [
        "CREATE DATABASE unrelated",
        "CREATE SCHEMA unauthorized",
        "TRUNCATE accounts",
        "DELETE FROM accounts",
        "UPDATE accounts SET initial_balance_cents=0",
        "UPDATE lab_metadata SET token='invalid'",
        "ALTER TABLE accounts ADD COLUMN bad int",
        "SET ROLE dbresilience_owner",
        "CREATE ROLE unauthorized",
    ],
)
def test_application_role_permissions(db, statement):
    with connect(db) as conn:
        role = conn.execute(
            "SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname=current_user"
        ).fetchone()
        assert not any(role.values())
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(statement)


def test_negative_balance_constraint_rejects_write(db):
    before = snapshot(db)
    with connect(db) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE accounts SET balance_cents=-1 WHERE account_id=1")
    assert snapshot(db) == before


def test_exact_funds_and_destination_bigint_boundary(db):
    with connect(db, admin=True) as conn:
        conn.execute(
            "UPDATE accounts SET balance_cents=%s, initial_balance_cents=%s WHERE account_id=2",
            (MAX_BIGINT - 100000, MAX_BIGINT - 100000),
        )
    result = transfer(db, 1, 2, 100000, KEY)
    assert result["state"] == "confirmed"
    state = snapshot(db)
    assert [a["balance_cents"] for a in state["accounts"][:2]] == [0, MAX_BIGINT]
    assert [(e["account_id"], e["delta_cents"]) for e in state["ledger_entries"]] == [
        (1, -100000),
        (2, 100000),
    ]
    assert verify(db)["ok"]
