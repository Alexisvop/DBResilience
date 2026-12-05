"""Reconcile balances and exact ledger legs using one consistent read snapshot."""

from dbresilience.database import connect


def verify(config):
    with connect(config) as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        totals = conn.execute(
            "SELECT count(*) AS accounts, coalesce(sum(balance_cents),0) AS total_cents, "
            "coalesce(sum(initial_balance_cents),0) AS initial_total_cents, "
            "count(*) FILTER (WHERE balance_cents < 0) AS negative_accounts FROM accounts"
        ).fetchone()
        for name in ("total_cents", "initial_total_cents"):
            totals[name] = int(totals[name])
        bad_accounts = conn.execute(
            "SELECT count(*) AS n FROM accounts a LEFT JOIN "
            "(SELECT account_id, sum(delta_cents) AS delta FROM ledger_entries "
            "GROUP BY account_id) l "
            "USING (account_id) WHERE a.balance_cents::numeric <> "
            "a.initial_balance_cents::numeric + coalesce(l.delta,0)"
        ).fetchone()["n"]
        bad_transfers = conn.execute(
            "SELECT count(*) AS n FROM (SELECT t.transfer_id FROM transfers t "
            "LEFT JOIN ledger_entries l USING (transfer_id) GROUP BY t.transfer_id "
            "HAVING count(l.account_id) <> 2 OR sum(l.delta_cents::numeric) <> 0 OR "
            "count(*) FILTER (WHERE l.account_id=t.from_account AND "
            "l.delta_cents::numeric=-t.amount_cents::numeric) <> 1 OR "
            "count(*) FILTER (WHERE l.account_id=t.to_account AND "
            "l.delta_cents=t.amount_cents) <> 1) broken"
        ).fetchone()["n"]
        count = conn.execute("SELECT count(*) AS n FROM transfers").fetchone()["n"]
        return {
            **totals,
            "transfers": count,
            "unreconciled_accounts": bad_accounts,
            "unbalanced_transfers": bad_transfers,
            "ok": totals["total_cents"] == totals["initial_total_cents"]
            and totals["negative_accounts"] == bad_accounts == bad_transfers == 0,
        }
