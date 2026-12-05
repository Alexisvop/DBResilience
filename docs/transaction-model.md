# Transaction model and invariants

`accounts` has a positive BIGINT ID, synthetic owner label, immutable-to-application
initial balance, nonnegative BIGINT current balance, and creation/update timestamps.
`transfers` has a UUID primary key, distinct source/destination foreign keys, positive
BIGINT amount, final state `confirmed` and a transaction timestamp.
`ledger_entries` has a transfer/account composite primary key, foreign keys and a nonzero
BIGINT signed delta. Each application transfer writes exactly one debit and one credit.

Only confirmed transfers persist. A rejection or aborted transfer has no final record.
Sequence of one transfer on one connection:

1. Validate integer IDs, UUID, positive amount, distinct accounts and BIGINT bounds.
2. Begin `READ COMMITTED` explicitly.
3. Acquire a transaction advisory lock on `hashtextextended(canonical_uuid, 0)`.
4. Read an existing transfer, return it if parameters match, reject conflicting reuse.
5. Otherwise select both account rows `ORDER BY account_id FOR UPDATE`.
6. Reject absent accounts, insufficient funds or destination overflow before writing.
7. Update both balances; insert the confirmed transfer and its two ledger legs.
8. Send COMMIT. Only return success after PostgreSQL acknowledges it.

The advisory lock is always acquired before account locks. Canonical UUID strings prevent
alternate UUID spellings from acquiring different locks. Hash collisions serialize unrelated
requests but do not affect correctness. A primary key remains the final uniqueness boundary.
Account IDs cannot be updated by the application role, so row ordering is stable.

`READ COMMITTED` provides a fresh snapshot for the existing-transfer query after an advisory
lock wait. Row locks protect the only rows involved in the balance decision and see updated
committed balances after a wait. This makes the transfer safe without serializing unrelated
accounts. See [PostgreSQL isolation](https://www.postgresql.org/docs/18/transaction-iso.html).
The implementation does not automatically retry lock timeouts or other database errors.

Exceptions before COMMIT request ROLLBACK and close the connection; no code sends COMMIT
from a connection context manager on this path. A network failure during COMMIT is
`CommitUnknown`. Server integrity errors (class 23), `40001` (serialization failure), and
`40P01` (deadlock) establish an aborted transaction and are reported as `RolledBack`.
The rest are classified conservatively as unknown: class 40 is not a blanket rollback
rule, because `40003` means statement completion unknown. `08007` means transaction
resolution unknown. Unrecognized COMMIT errors also retain uncertainty.
This follows the [psycopg transaction model](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).

`KeyboardInterrupt` before COMMIT requests rollback and propagates unchanged. During the
COMMIT call it becomes `CommitUnknown`, with the original UUID and same-payload reconciliation
instructions. The CLI emits `outcome=unknown`, `transfer_id`, and exit code 3. This narrow
handler does not swallow `SystemExit` or unrelated process-control exceptions. A process
exit during COMMIT still requires external reconciliation; no success or rollback is claimed.

Reconciliation uses the same UUID and identical source/destination/amount. A visible matching
record proves completion. Absence in a query does not prove an earlier request has finished.
A retry waits for the UUID lock and either replays the committed record or performs the
single logical transfer after an earlier rollback. This is idempotent transfer processing,
not a guarantee of exactly-once message delivery.

`confirmed_at` uses `transaction_timestamp()`; the client does not claim it measures the
instant the commit became durable. `updated_at` uses `clock_timestamp()` during the update.

| Invariant | Enforcement and evidence |
| --- | --- |
| INV-01 Nonnegative balance | SQL CHECK, locked sufficient-funds validation, TX-02/TX-05 |
| INV-02 Conserved total | Paired updates; sum(current) = sum(initial) in integrity snapshot |
| INV-03 Failed request has no effects | TX-02/TX-03 compare full rows including timestamps |
| INV-04 No duplicate debit | UUID primary key + advisory lock; TX-04 and same-UUID concurrency |
| INV-05 Complete transfer | One SQL transaction; each account reconciles to initial + ledger |
| INV-06 Balanced ledger | Exactly two matching legs and numeric sum zero per transfer |
| INV-07 Normal restart persistence | Full before/after snapshots and stable cluster identifier |
| INV-08 Consistent concurrency | Double spend, opposing directions, UUID contention and lock wait tests |

Integrity reads all checks under one read-only `REPEATABLE READ` snapshot. PostgreSQL SUM
of BIGINT uses NUMERIC, avoiding aggregation overflow; Python emits exact integer totals.
It verifies both matching ledger accounts/signs/amounts, not merely a zero aggregate sum.
Each account must equal its initial balance plus all ledger deltas. Broken balances and
ledger legs are modeled independently in session-local temporary tables by a guarded test
admin. The actual verification queries run against these tables; closing the session removes
them. Persistent lab rows are not corrupted. A separate test proves the persistent schema's
negative-balance CHECK rejects a write without changing the stored snapshot.

Cross-row ledger reconciliation is an application invariant and an automated audit, not
a deferred SQL constraint. A client with the application password can bypass Python and
use its DML grants incorrectly; constraints prevent negative balances and malformed rows,
but cannot prove an arbitrary direct-SQL operation follows the transfer protocol.
