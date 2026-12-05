"""Small JSON CLI; database diagnostics and credentials never reach terminal output."""

import argparse
import json
import sys
from uuid import UUID

import psycopg

from dbresilience.config import Config, ConfigurationError
from dbresilience.database import connect, seed
from dbresilience.integrity import verify
from dbresilience.transfers import CommitUnknown, Rejected, RolledBack, transfer


def main(argv=None):
    parser = argparse.ArgumentParser(prog="dbresilience")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed")
    commands.add_parser("balances")
    commands.add_parser("verify-integrity")
    inspect = commands.add_parser("inspect-transfer")
    inspect.add_argument("transfer_id", type=UUID)
    send = commands.add_parser("transfer")
    send.add_argument("from_account", type=int)
    send.add_argument("to_account", type=int)
    send.add_argument("amount_cents", type=int)
    send.add_argument("transfer_id", type=UUID)
    args = parser.parse_args(argv)
    try:
        config = Config.load()
        if args.command == "seed":
            result = seed(config)
        elif args.command == "transfer":
            result = transfer(
                config, args.from_account, args.to_account, args.amount_cents, args.transfer_id
            )
        elif args.command == "verify-integrity":
            result = verify(config)
        else:
            with connect(config) as conn:
                if args.command == "balances":
                    result = conn.execute("SELECT * FROM accounts ORDER BY account_id").fetchall()
                else:
                    result = conn.execute(
                        "SELECT * FROM transfers WHERE transfer_id=%s", (args.transfer_id,)
                    ).fetchone()
                    if result is None:
                        result = {"state": "not_observed", "transfer_id": args.transfer_id}
        print(json.dumps(result, default=str, sort_keys=True))
        return 1 if isinstance(result, dict) and result.get("ok") is False else 0
    except (Rejected, ConfigurationError) as exc:
        print(json.dumps({"outcome": "rejected", "message": str(exc)}), file=sys.stderr)
        return 2
    except CommitUnknown as exc:
        print(
            json.dumps(
                {"outcome": "unknown", "transfer_id": str(args.transfer_id), "message": str(exc)}
            ),
            file=sys.stderr,
        )
        return 3
    except RolledBack as exc:
        print(json.dumps({"outcome": "rolled_back", "message": str(exc)}), file=sys.stderr)
        return 4
    except psycopg.Error:
        print(
            '{"outcome":"database_error","message":"Database operation failed; '
            'no success acknowledged. See the reconciliation procedure."}',
            file=sys.stderr,
        )
        return 5


if __name__ == "__main__":
    sys.exit(main())
