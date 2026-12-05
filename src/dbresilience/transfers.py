"""One transfer, one PostgreSQL transaction, success only after COMMIT acknowledgement."""

from contextlib import closing, suppress
from uuid import UUID

import psycopg

from dbresilience.database import connect

MAX_BIGINT = 2**63 - 1


class Rejected(ValueError):
    """The request was rejected without a committed transfer."""


class RolledBack(RuntimeError):
    """PostgreSQL rejected the transaction or the client aborted before COMMIT."""


class CommitUnknown(RuntimeError):
    """COMMIT acknowledgement was lost; reconcile using the transfer UUID."""


def validate(from_account, to_account, amount_cents, transfer_id):
    for value in (from_account, to_account):
        if type(value) is not int or not 1 <= value <= MAX_BIGINT:
            raise Rejected("Account IDs must be positive BIGINT integers.")
    if from_account == to_account:
        raise Rejected("Source and destination must differ.")
    if type(amount_cents) is not int or not 1 <= amount_cents <= MAX_BIGINT:
        raise Rejected("Amount must be a positive BIGINT integer in cents.")
    try:
        return transfer_id if isinstance(transfer_id, UUID) else UUID(transfer_id)
    except (ValueError, TypeError, AttributeError):
        raise Rejected("Transfer ID must be a valid UUID.") from None


def transfer(config, from_account, to_account, amount_cents, transfer_id):
    transfer_id = validate(from_account, to_account, amount_cents, transfer_id)
    with closing(connect(config)) as conn:
        conn.execute("BEGIN ISOLATION LEVEL READ COMMITTED")
        try:
            # Serialize identical UUIDs first; hash collisions only serialize unrelated work.
            conn.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(transfer_id),)
            )
            existing = conn.execute(
                "SELECT * FROM transfers WHERE transfer_id = %s", (transfer_id,)
            ).fetchone()
            if existing:
                if (existing["from_account"], existing["to_account"], existing["amount_cents"]) != (
                    from_account,
                    to_account,
                    amount_cents,
                ):
                    raise Rejected("Idempotency conflict: UUID already has different parameters.")
                result = {**existing, "replayed": True}
            else:
                accounts = conn.execute(
                    "SELECT account_id, balance_cents FROM accounts "
                    "WHERE account_id IN (%s, %s) ORDER BY account_id FOR UPDATE",
                    (from_account, to_account),
                ).fetchall()
                balances = {a["account_id"]: a["balance_cents"] for a in accounts}
                if len(balances) != 2:
                    raise Rejected("Source or destination account does not exist.")
                if balances[from_account] < amount_cents:
                    raise Rejected("Insufficient funds.")
                if balances[to_account] > MAX_BIGINT - amount_cents:
                    raise Rejected("Destination balance would overflow BIGINT.")
                conn.execute(
                    "UPDATE accounts SET balance_cents = balance_cents + "
                    "CASE WHEN account_id = %s THEN -%s ELSE %s END, "
                    "updated_at = clock_timestamp() WHERE account_id IN (%s, %s)",
                    (from_account, amount_cents, amount_cents, from_account, to_account),
                )
                result = conn.execute(
                    "INSERT INTO transfers (transfer_id, from_account, to_account, amount_cents) "
                    "VALUES (%s, %s, %s, %s) RETURNING *",
                    (transfer_id, from_account, to_account, amount_cents),
                ).fetchone()
                conn.execute(
                    "INSERT INTO ledger_entries VALUES (%s, %s, %s), (%s, %s, %s)",
                    (
                        transfer_id,
                        from_account,
                        -amount_cents,
                        transfer_id,
                        to_account,
                        amount_cents,
                    ),
                )
                result["replayed"] = False
        except BaseException as exc:
            with suppress(psycopg.Error):
                conn.execute("ROLLBACK")
            if isinstance(exc, (Rejected, KeyboardInterrupt, SystemExit)):
                raise
            raise RolledBack("Aborted before COMMIT; no transfer committed.") from None
        try:
            conn.execute("COMMIT")
        except (psycopg.Error, KeyboardInterrupt) as exc:
            # Class 40 also contains 40003 (unknown); only known aborts are definitive.
            state = getattr(exc, "sqlstate", None)
            confirmed_abort = state is not None and (
                state.startswith("23") or state in {"40001", "40P01"}
            )
            if not confirmed_abort:
                raise CommitUnknown(
                    f"Commit outcome unknown; inspect transfer UUID {transfer_id}. "
                    "Reconcile using the same UUID and identical parameters; never a new UUID."
                ) from None
            with suppress(psycopg.Error):
                conn.execute("ROLLBACK")
            raise RolledBack("PostgreSQL rejected COMMIT; transaction was not confirmed.") from None
        return result
