"""Observe actual PostgreSQL blockers before releasing the first transfer's transaction."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic
from uuid import UUID

import pytest
from test_transactions import snapshot

from dbresilience import transfers
from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.transfers import Rejected, RolledBack, transfer

pytestmark = pytest.mark.integration
KEY = UUID("30000000-0000-0000-0000-000000000001")
OTHER_KEY = UUID("30000000-0000-0000-0000-000000000002")


@pytest.mark.parametrize(
    "case",
    ["same_uuid_commit", "same_uuid_rollback", "conflicting_uuid", "opposite", "double_spend"],
)
def test_proven_transaction_contention(db, monkeypatch, case):
    first_request = (1, 2, 1000, KEY)
    second_request = first_request
    if case == "conflicting_uuid":
        second_request = (1, 2, 1001, KEY)
    elif case == "opposite":
        second_request = (2, 1, 700, OTHER_KEY)
    elif case == "double_spend":
        first_request = (1, 2, 70000, KEY)
        second_request = (1, 3, 70000, OTHER_KEY)

    first_written, second_connected, release = Event(), Event(), Event()
    pids = []
    original_connect = transfers.connect

    class HeldConnection:
        def __init__(self, conn):
            self.conn = conn

        def execute(self, query, params=None):
            cursor = self.conn.execute(query, params)
            if query.startswith("INSERT INTO ledger_entries"):
                first_written.set()
                if not release.wait(timeout=10):
                    raise RuntimeError("Controller did not release the first transaction")
                if case == "same_uuid_rollback":
                    raise RuntimeError("Controlled pre-COMMIT abort after all writes")
            return cursor

        def close(self):
            self.conn.close()

    def observed_connect(config):
        conn = original_connect(config)
        pids.append(conn.info.backend_pid)
        if len(pids) == 1:
            return HeldConnection(conn)
        second_connected.set()
        return conn

    monkeypatch.setattr(transfers, "connect", observed_connect)
    with connect(db, admin=True) as observer, ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(transfer, db, *first_request)
        try:
            assert first_written.wait(timeout=5), "First transaction never reached the write gate"
            second = pool.submit(transfer, db, *second_request)
            assert second_connected.wait(timeout=5), "Second requester never connected"
            deadline = monotonic() + 5
            while monotonic() < deadline:
                wait = observer.execute(
                    "SELECT %s = ANY(pg_blocking_pids(%s)) AS blocked, EXISTS ("
                    "SELECT 1 FROM pg_locks WHERE pid=%s AND NOT granted "
                    "AND locktype='advisory') AS advisory",
                    (pids[0], pids[1], pids[1]),
                ).fetchone()
                if wait["blocked"]:
                    break
            assert wait["blocked"], "No actual first-requester/second-requester contention observed"
            assert wait["advisory"] is (first_request[3] == second_request[3])
            assert not first.done() and not second.done()
        finally:
            # Release even on assertion failure before executor shutdown waits for the workers.
            release.set()

        if case == "same_uuid_rollback":
            with pytest.raises(RolledBack, match="before COMMIT"):
                first.result(timeout=10)
            assert not second.result(timeout=10)["replayed"]
            committed = [second_request]
        else:
            assert not first.result(timeout=10)["replayed"]
            committed = [first_request]
            if case in {"conflicting_uuid", "double_spend"}:
                message = "conflict" if case == "conflicting_uuid" else "Insufficient"
                with pytest.raises(Rejected, match=message):
                    second.result(timeout=10)
            else:
                assert second.result(timeout=10)["replayed"] is (case == "same_uuid_commit")
                if case == "opposite":
                    committed.append(second_request)

    state = snapshot(db)
    balances = {n: 100000 for n in range(1, 11)}
    expected_legs = set()
    for source, destination, amount, key in committed:
        balances[source] -= amount
        balances[destination] += amount
        expected_legs.update({(key, source, -amount), (key, destination, amount)})
    assert {a["account_id"]: a["balance_cents"] for a in state["accounts"]} == balances
    assert min(balances.values()) >= 0 and sum(balances.values()) == 1000000
    assert len(state["transfers"]) == len(committed)
    assert {
        (t["from_account"], t["to_account"], t["amount_cents"], t["transfer_id"])
        for t in state["transfers"]
    } == set(committed)
    assert all(t["state"] == "confirmed" for t in state["transfers"])
    assert len(state["ledger_entries"]) == 2 * len(committed)
    assert {
        (e["transfer_id"], e["account_id"], e["delta_cents"]) for e in state["ledger_entries"]
    } == expected_legs
    assert verify(db)["ok"]
    print(f"CONTENTION {case}: blocker observed; exact balances/UUIDs/ledger; total=1000000")
