"""Append-only per-run evidence; completed measurements never overwrite earlier runs."""

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from dbresilience.crash_safety import require
from dbresilience.database import connect
from dbresilience.execution import current_deadline, deadline_scope, run_command
from dbresilience.safety import ROOT


class PublicationError(RuntimeError):
    """The run could not publish a complete final evidence set."""


def atomic_create(path, data):
    """Publish an exclusively created file without replacing any existing destination."""
    path = Path(path)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    failure = None
    try:
        with temporary.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if current_deadline() is not None:
            current_deadline().check()
        os.link(temporary, path, follow_symlinks=False)
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError as cleanup_error:
            if failure is not None:
                failure.add_note(f"Temporary-file cleanup failed: {type(cleanup_error).__name__}")
            else:
                raise


STATUSES = {"passed", "failed", "skipped", "inconclusive"}


def json_text(value):
    return json.dumps(value, default=str, sort_keys=True, indent=2) + "\n"


def snapshot(config):
    with connect(config) as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return {
            table: conn.execute(f"SELECT * FROM lab.{table} ORDER BY 1,2").fetchall()
            for table in ("accounts", "transfers", "ledger_entries")
        }


def snapshot_hash(value):
    return hashlib.sha256(json_text(value).encode()).hexdigest()


def check_extension(before, after, acknowledged):
    """Independent reference model: exact old rows plus each new transfer and its two legs."""
    old_transfers = {str(t["transfer_id"]): t for t in before["transfers"]}
    expected = {a["account_id"]: a["balance_cents"] for a in before["accounts"]}
    requested = {str(t["transfer_id"]): t for t in acknowledged}
    require(len(requested) == len(acknowledged), "Duplicate acknowledged UUID in evidence.")
    new = {str(t["transfer_id"]): t for t in after["transfers"]}
    require(set(new) == set(old_transfers) | set(requested), "Unexpected transfer set.")
    for key, row in old_transfers.items():
        require(new[key] == row, "Previously confirmed transfer changed.")
    legs = {
        (str(x["transfer_id"]), x["account_id"], x["delta_cents"]) for x in before["ledger_entries"]
    }
    for key, row in requested.items():
        require(key not in old_transfers, "Experiment UUID reused from an earlier run.")
        actual = new[key]
        require(
            all(actual[k] == row[k] for k in ("from_account", "to_account", "amount_cents"))
            and actual["state"] == "confirmed",
            "Transfer payload mismatch.",
        )
        source, destination, amount = row["from_account"], row["to_account"], row["amount_cents"]
        expected[source] -= amount
        expected[destination] += amount
        legs.update({(key, source, -amount), (key, destination, amount)})
    actual_legs = {
        (str(x["transfer_id"]), x["account_id"], x["delta_cents"]) for x in after["ledger_entries"]
    }
    require(
        actual_legs == legs and len(after["ledger_entries"]) == len(legs),
        "Ledger does not match exact debit/credit model.",
    )
    require(
        {a["account_id"]: a["balance_cents"] for a in after["accounts"]} == expected
        and min(expected.values()) >= 0
        and sum(expected.values()) == sum(a["balance_cents"] for a in before["accounts"]),
        "Balances do not match conserved reference model.",
    )


class Record:
    def __init__(self, scenario, directory, seed=20261024):
        directory = Path(directory).resolve()
        require(directory.is_relative_to(ROOT), "Evidence must stay inside this repository.")
        run_id = str(uuid4())
        self.folder = directory / f"{scenario}-{run_id}"
        self.folder.mkdir(parents=True, exist_ok=False)
        commit = run_command(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=True
        ).stdout.strip()
        dirty = bool(
            run_command(
                ["git", "status", "--porcelain"],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=True,
            ).stdout
        )
        sources = {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for base in ("src", "infra", "sql")
            for p in (ROOT / base).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        }
        sources["compose.phase2.yaml"] = hashlib.sha256(
            (ROOT / "compose.phase2.yaml").read_bytes()
        ).hexdigest()
        self.value = {
            "schema_version": 2,
            "scenario_id": scenario,
            "run_id": run_id,
            "utc_timestamp": datetime.now(UTC).isoformat(),
            "git_commit_sha": commit,
            "working_tree_dirty": dirty,
            "executed_source_sha256": sources,
            "synthetic_seed": seed,
            "status": "inconclusive",
            "events": [],
            "acknowledged_transfer_uuids": [],
            "commit_outcomes": [],
            "known_limitations": [],
        }
        self._finalization_attempted = False
        self.save("initial.json", self.value)

    def save(self, name, value):
        require(Path(name).name == name, "Artifact name must be a basename.")
        atomic_create(self.folder / name, json_text(value).encode())

    def event(self, name, **values):
        row = {"utc": datetime.now(UTC).isoformat(), "event": name, **values}
        self.value["events"].append(row)
        with (self.folder / "events.jsonl").open("a") as stream:
            stream.write(json.dumps(row, default=str) + "\n")
            stream.flush()

    def _validate_artifacts(self, status):
        required = {"initial.json", "events.jsonl"}
        if status == "passed":
            required |= {"before.json", "after.json", "wal-before.json", "wal-after.json"}
            require(
                self.value.get("integrity_verification", {}).get("ok") is True,
                "A passed run requires successful integrity verification.",
            )
            if self.value["scenario_id"] in {"CR-02", "CR-LOAD"}:
                required |= {
                    "fault.json",
                    "pre-crash.json",
                    "wal-pre-crash.json",
                    "recovery-logs.json",
                    "recovered-before-reconciliation.json",
                }
        require(
            all(
                (self.folder / name).is_file() and not (self.folder / name).is_symlink()
                for name in required
            ),
            "Required experiment artifacts are missing.",
        )
        require(
            not any(
                (self.folder / name).exists()
                for name in ("result.json", "summary.md", "sha256.json", "incomplete.json")
            ),
            "Existing finalization artifacts must not be overwritten.",
        )
        for path in self.folder.iterdir():
            require(
                path.is_file() and not path.is_symlink() and not path.name.endswith(".tmp"),
                "Unexpected or incomplete experiment artifact.",
            )
            if path.suffix == ".json":
                json.loads(path.read_text())
        events = [
            json.loads(line) for line in (self.folder / "events.jsonl").read_text().splitlines()
        ]
        require(events == self.value["events"], "Event history is incomplete or inconsistent.")

    def finish(self, status):
        with deadline_scope(30, inherit=False, check_exit=False):
            return self._finish(status)

    def _finish(self, status):
        require(status in STATUSES, "Invalid experiment status.")
        if self._finalization_attempted:
            raise PublicationError("Finalization already attempted; preserve and inspect this run.")
        self._finalization_attempted = True
        try:
            self._validate_artifacts(status)
            value = {
                **self.value,
                "status": status,
                "finished_at_utc": datetime.now(UTC).isoformat(),
            }
            result = json_text(value).encode()
            summary = (
                f"# {value['scenario_id']}\n\nRun: `{value['run_id']}`\n\n"
                f"Status: **{status}**\n\nSee [structured result](result.json) and "
                "[event sequence](events.jsonl). Source hashes identify the executed code.\n"
            ).encode()
            atomic_create(self.folder / "summary.md", summary)
            hashes = {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(self.folder.iterdir())
            }
            hashes["result.json"] = hashlib.sha256(result).hexdigest()
            self.save("sha256.json", hashes)
            for name, expected in hashes.items():
                data = result if name == "result.json" else (self.folder / name).read_bytes()
                require(
                    hashlib.sha256(data).hexdigest() == expected,
                    "Prepared experiment artifact hash mismatch.",
                )
            # The final result is the completion marker: no fallible artifact I/O follows it.
            atomic_create(self.folder / "result.json", result)
            self.value = value
        except Exception as error:
            message = (
                "Final result is published; inspect the manifest after publication cleanup failure."
                if (self.folder / "result.json").exists()
                else "Evidence publication failed; run remains incomplete."
            )
            raise PublicationError(message) from error

    def note_incomplete(self, execution_error, publication_error=None):
        """Best effort only: never mask the execution error or alter an existing final result."""
        error = execution_error or publication_error
        if (self.folder / "result.json").exists():
            if error is not None:
                error.add_note("Existing result preserved; inspect its evidence manifest.")
            return
        try:
            self.save(
                "incomplete.json",
                {
                    "status": "inconclusive",
                    "run_id": self.value["run_id"],
                    "execution_failure": type(execution_error).__name__
                    if execution_error
                    else None,
                    "publication_failure": type(publication_error).__name__
                    if publication_error
                    else None,
                    "instruction": "Preserve this directory; never retry finalization in place.",
                },
            )
        except Exception as note_error:
            if error is not None:
                error.add_note(f"Incomplete-run marker unavailable: {type(note_error).__name__}")
