"""Independent violations in session-local tables; persistent lab rows are never corrupted."""

import pytest

from dbresilience import integrity
from dbresilience.database import connect
from dbresilience.transfers import MAX_BIGINT

pytestmark = pytest.mark.integration
KEY = "20000000-0000-0000-0000-000000000001"


@pytest.mark.parametrize(
    "case,bad_accounts,bad_transfers,negative",
    [
        ("valid", 0, 0, 0),
        ("missing_credit", 1, 1, 0),
        ("missing_debit", 1, 1, 0),
        ("incorrect_amount", 1, 1, 0),
        ("swapped_accounts", 2, 1, 0),
        ("balanced_balance_tampering", 2, 0, 0),
        ("negative_balance", 0, 0, 1),
        ("bigint_boundary", 0, 0, 0),
    ],
)
def test_integrity_independent_synthetic_states(
    lab_config, monkeypatch, case, bad_accounts, bad_transfers, negative
):
    accounts = [(1, 100, 90), (2, 100, 110)]
    amount = 10
    legs = [(KEY, 1, -10), (KEY, 2, 10)]
    if case == "missing_credit":
        legs = legs[:1]
    elif case == "missing_debit":
        legs = legs[1:]
    elif case == "incorrect_amount":
        legs[1] = (KEY, 2, 9)
    elif case == "swapped_accounts":
        legs = [(KEY, 2, -10), (KEY, 1, 10)]
    elif case == "balanced_balance_tampering":
        accounts = [(1, 100, 89), (2, 100, 111)]
    elif case == "negative_balance":
        accounts = [(1, 100, -1), (2, 100, 201)]
        amount, legs = 101, [(KEY, 1, -101), (KEY, 2, 101)]
    elif case == "bigint_boundary":
        accounts = [(1, MAX_BIGINT, MAX_BIGINT - 1), (2, MAX_BIGINT - 1, MAX_BIGINT)]
        amount, legs = 1, [(KEY, 1, -1), (KEY, 2, 1)]

    # Admin can create TEMP objects; constraints are intentionally absent only in these doubles.
    with connect(lab_config, admin=True) as conn:
        conn.execute(
            "CREATE TEMP TABLE accounts "
            "(account_id bigint, initial_balance_cents bigint, balance_cents bigint)"
        )
        conn.execute(
            "CREATE TEMP TABLE transfers "
            "(transfer_id uuid PRIMARY KEY, from_account bigint, "
            "to_account bigint, amount_cents bigint)"
        )
        conn.execute(
            "CREATE TEMP TABLE ledger_entries "
            "(transfer_id uuid, account_id bigint, delta_cents bigint)"
        )
        with conn.cursor() as cursor:
            cursor.executemany("INSERT INTO pg_temp.accounts VALUES (%s,%s,%s)", accounts)
            cursor.execute("INSERT INTO pg_temp.transfers VALUES (%s,1,2,%s)", (KEY, amount))
            cursor.executemany("INSERT INTO pg_temp.ledger_entries VALUES (%s,%s,%s)", legs)
        monkeypatch.setattr(integrity, "connect", lambda _: conn)
        report = integrity.verify(lab_config)
    assert report["unreconciled_accounts"] == bad_accounts
    assert report["unbalanced_transfers"] == bad_transfers
    assert report["negative_accounts"] == negative
    assert report["ok"] is (bad_accounts == bad_transfers == negative == 0)
    assert report["total_cents"] == report["initial_total_cents"]
    assert report["total_cents"] == (2 * MAX_BIGINT - 1 if case == "bigint_boundary" else 200)
