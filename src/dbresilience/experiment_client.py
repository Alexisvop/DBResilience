"""Private subprocess entry point; receives bounded synthetic work through an inherited socket."""

import socket
import sys
from pathlib import Path

from dbresilience.config import Config
from dbresilience.crash_safety import check_config
from dbresilience.execution import Channel, Deadline, deadline_scope
from dbresilience.experiments import _client
from dbresilience.transfers import validate


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) < 3:
        raise ValueError("An inherited experiment socket is required.")
    channel = Channel(socket.socket(fileno=int(sys.argv[1])))
    try:
        with deadline_scope(10):
            work = channel.recv()
        with deadline_scope(deadline=Deadline(expires=work["expires"])):
            config = Config.load(Path(work["env_file"]), test=work["test"])
            check_config(config)
            if work["mode"] not in {"graceful", "abrupt", "after-driver-ack", "crash"}:
                raise ValueError("Invalid client mode.")
            if not 1 <= len(work["items"]) <= 11:
                raise ValueError("Invalid bounded workload size.")
            for item in work["items"]:
                validate(
                    item["from_account"],
                    item["to_account"],
                    item["amount_cents"],
                    item["transfer_id"],
                )
            _client(config, work["items"], work["mode"], channel)
    finally:
        channel.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"Experiment client failed: {type(error).__name__}") from None
