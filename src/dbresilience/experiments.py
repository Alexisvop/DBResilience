"""Bounded Phase 2 scenarios. SIGKILL requires explicit CLI opt-in and enrolled target IDs."""

import argparse
import os
import random
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import Event
from uuid import UUID, uuid5

import psycopg

from dbresilience import transfers
from dbresilience.config import Config, ConfigurationError
from dbresilience.crash_safety import (
    docker,
    inject,
    receipt_path,
    require,
    verify_target,
)
from dbresilience.database import connect
from dbresilience.execution import (
    Deadline,
    DeadlineExpired,
    current_deadline,
    deadline_scope,
    run_command,
)
from dbresilience.experiment_evidence import (
    PublicationError,
    Record,
    check_extension,
    json_text,
    snapshot,
)
from dbresilience.integrity import verify
from dbresilience.owned_clients import CleanupIncomplete, launch_client
from dbresilience.wal import inspect_wal, lsn_number

SCENARIOS = frozenset({"WAL-01", "CR-01", "CR-02", "CR-03", "CR-LOAD"})
DESTRUCTIVE_SCENARIOS = frozenset({"CR-02", "CR-LOAD"})


def wait_until(predicate, timeout=30):
    with deadline_scope(timeout) as budget:
        while True:
            budget.check()
            result = predicate()
            budget.check()
            if result:
                return result
            Event().wait(min(0.05, budget.remaining()))


def commit_outcome(transfer_id, client, supervisor, commit_sent, driver_ack, effect):
    require(
        client
        in {
            "acknowledged",
            "unknown",
            "aborted_before_commit",
            "rejected",
            "rolled_back",
            "response_not_delivered",
        },
        "Invalid client outcome.",
    )
    require(
        supervisor
        in {"commit_ack_observed", "commit_not_sent", "no_commit_before_fault", "not_observed"},
        "Invalid supervisor observation.",
    )
    require(commit_sent is None or type(commit_sent) is bool, "Invalid COMMIT observation.")
    require(
        type(driver_ack) is bool and (not driver_ack or commit_sent is True),
        "An ACK requires a sent COMMIT.",
    )
    require(
        (supervisor == "commit_ack_observed") == driver_ack,
        "Supervisor knowledge must agree with the observed driver ACK.",
    )
    require(effect in {"committed", "rolled_back", "not_observed"}, "Invalid database effect.")
    require(not driver_ack or effect == "committed", "An acknowledged commit cannot be rollback.")
    return {
        "transfer_id": str(transfer_id),
        "client_observed_outcome": client,
        "supervisor_observed_state": supervisor,
        "commit_sent": commit_sent,
        "driver_ack_received": driver_ack,
        "postgres_effect_after_reconciliation": effect,
    }


def request(run_id, number, source=1, destination=2, amount=123):
    return {
        "transfer_id": str(uuid5(UUID(run_id), str(number))),
        "from_account": source,
        "to_account": destination,
        "amount_cents": amount,
    }


def apply(config, item):
    return transfers.transfer(
        config, item["from_account"], item["to_account"], item["amount_cents"], item["transfer_id"]
    )


def _client(config, items, mode, pipe):
    """Child-local connection adapter; production transaction code remains unchanged."""
    original = transfers.connect

    def terminal(message):
        expired = False
        try:
            if current_deadline() is not None:
                current_deadline().check()
        except DeadlineExpired:
            expired = True
        with deadline_scope(1, inherit=False):
            pipe.send({**message, "deadline_expired": expired})

    observation = {"commit_sent": False, "driver_ack_received": False}
    try:
        for item in items[:-1]:
            result = apply(config, item)
            pipe.send({"event": "acknowledged", "request": item, "replayed": result["replayed"]})

        class ControlledConnection:
            def __init__(self):
                self.conn = original(config)

            def execute(self, sql, params=None):
                if sql != "COMMIT":
                    return self.conn.execute(sql, params)
                if mode == "after-driver-ack":
                    self.conn.execute(sql, params)
                    observation.update(commit_sent=True, driver_ack_received=True)
                    pipe.send(
                        {
                            "event": "ready",
                            "backend_pid": self.conn.info.backend_pid,
                            "commit_sent": True,
                            "driver_ack_received": True,
                        }
                    )
                    require(pipe.poll(60), "Supervisor failed to release client.")
                    pipe.recv()
                    os._exit(74)  # Actual child exit before delivery to the supervising caller.
                pending = self.conn.execute(
                    "SELECT count(*) AS n FROM ledger_entries WHERE transfer_id=%s",
                    (items[-1]["transfer_id"],),
                ).fetchone()["n"]
                pipe.send(
                    {
                        "event": "ready",
                        "backend_pid": self.conn.info.backend_pid,
                        "commit_sent": False,
                        "driver_ack_received": False,
                        "uncommitted_ledger_entries": pending,
                    }
                )
                require(pipe.poll(60), "Supervisor failed to release client.")
                instruction = pipe.recv()
                if instruction == "abort":
                    if mode == "graceful":
                        raise KeyboardInterrupt
                    os._exit(73)  # Only this owned client process; no server or host process kill.
                observation["commit_sent"] = None
                result = self.conn.execute(sql, params)
                observation.update(commit_sent=True, driver_ack_received=True)
                return result

            def close(self):
                self.conn.close()

        transfers.connect = lambda _: ControlledConnection()
        result = apply(config, items[-1])
        pipe.send({"event": "acknowledged", "request": items[-1], "replayed": result["replayed"]})
    except KeyboardInterrupt:
        terminal({"event": "aborted_before_commit", "request": items[-1]})
    except transfers.CommitUnknown:
        terminal({"event": "unknown", "request": items[-1], **observation})
    except transfers.Rejected:
        terminal({"event": "rejected", "request": items[-1]})
    except transfers.RolledBack:
        terminal({"event": "rolled_back", "request": items[-1]})
    except Exception as error:
        terminal({"event": "failed", "error_type": type(error).__name__})
    finally:
        transfers.connect = original
        pipe.close()


def launch(config, items, mode):
    return launch_client(config, items, mode, current_deadline() or Deadline(90))


def receive(pipe, record, timeout=30):
    with deadline_scope(timeout) as budget:
        require(pipe.poll(budget.remaining()), "Child synchronization timed out.")
        message = pipe.recv()
        budget.check()
    record.event("client", **message)
    if message.get("deadline_expired"):
        raise DeadlineExpired("Owned client reported an expired operation budget.")
    require(message["event"] != "failed", "Child failed; inspect recorded exception type.")
    return message


def wait_ready(process, pipe, record):
    process.validate()
    acknowledged = []
    with deadline_scope(30):
        while True:
            message = receive(pipe, record)
            if message["event"] == "ready":
                return message, acknowledged
            require(message["event"] == "acknowledged", "Unexpected client state before barrier.")
            acknowledged.append(message["request"])


def finish_child(process, pipe, record, instruction):
    process.validate()
    with deadline_scope(30) as budget:
        pipe.send(instruction)
        process.wait(budget)
        messages = []
        while pipe.poll():
            try:
                messages.append(receive(pipe, record, timeout=budget.remaining()))
            except EOFError:
                break
        process.release()
        record.event("client_exit", exit_code=process.exitcode)
        return messages


def assert_open(config, ready):
    require(
        not ready["commit_sent"] and ready["uncommitted_ledger_entries"] == 2,
        "Client did not prove writes before COMMIT.",
    )
    with connect(config, admin=True) as conn:
        row = conn.execute(
            "SELECT state, xact_start IS NOT NULL AS open_transaction FROM pg_stat_activity "
            "WHERE pid=%s",
            (ready["backend_pid"],),
        ).fetchone()
    require(
        row and row["state"] == "idle in transaction" and row["open_transaction"],
        "Server did not confirm an open transaction.",
    )


def assert_client_gone(config, pid):
    def gone():
        with connect(config, admin=True) as conn:
            return conn.execute(
                "SELECT NOT EXISTS(SELECT FROM pg_stat_activity WHERE pid=%s) AS gone", (pid,)
            ).fetchone()["gone"]

    wait_until(gone)


def recover(config, target, record, since):
    # Offline checks still require the enrolled immutable ID, volume creation time and labels.
    with deadline_scope(90):
        return _recover(config, target, record, since)


def _recover(config, target, record, since):
    current = verify_target(config, running=False)
    require(current == target, "Recovery target changed.")
    started = time.monotonic()
    command = ["docker", "start", target["container_id"]]
    record.event("recovery_start", argv=command)
    docker(*command[1:])

    def ready():
        try:
            return verify_target(config) == target
        except (ConfigurationError, psycopg.Error):
            return False

    wait_until(ready, 90)
    record.event("authenticated_ready", elapsed_seconds=time.monotonic() - started)
    # PostgreSQL writes to stderr; use a dedicated capture to preserve both log streams below.
    result = run_command(
        ["docker", "logs", "--since", since, target["container_id"]],
        capture_output=True,
        text=True,
        timeout=30,
    )
    require(result.returncode == 0, "Recovery log capture failed.")
    logs = result.stdout + result.stderr
    record.save(
        "recovery-logs.json",
        {"argv": ["docker", "logs", "--since", since, target["container_id"]], "output": logs},
    )
    require(
        "database system was interrupted" in logs
        and "redo" in logs
        and "database system is ready to accept connections" in logs,
        "Crash recovery log markers were not observed.",
    )
    record.value["recovery_observations"] = {
        "authenticated_ready": True,
        "same_cluster_and_volume": True,
        "crash_recovery_log_markers": True,
    }


def run_scenario(config, scenario, directory, *, execute=False, container=None, cluster=None):
    with deadline_scope(180, check_exit=False):
        return _run_scenario(
            config, scenario, directory, execute=execute, container=container, cluster=cluster
        )


def _run_scenario(config, scenario, directory, *, execute=False, container=None, cluster=None):
    require(type(scenario) is str and scenario in SCENARIOS, "Unsupported scenario identifier.")
    require(type(execute) is bool, "Destructive authorization must be an explicit boolean.")
    if scenario in DESTRUCTIVE_SCENARIOS:
        require(
            execute is True and bool(container) and bool(cluster),
            "Crash scenarios require explicit authorization and both target identifiers.",
        )
    target = verify_target(config)
    if scenario in DESTRUCTIVE_SCENARIOS:
        require(
            execute
            and container == target["container_id"]
            and cluster == target["cluster_identifier"],
            "Crash scenarios require opt-in and both explicit enrolled identifiers.",
        )
    record = Record(scenario, directory)
    children = []
    failure = None
    try:
        before = snapshot(config)
        wal_before = inspect_wal(config)
        record.save("before.json", before)
        record.save("wal-before.json", wal_before)
        record.value.update(
            {
                "target": target,
                "postgres_version": wal_before["server"]["postgres_version"],
                "docker_image_digest": target["image"].split("@")[1],
                "configuration": wal_before["settings"],
                "pre_failure_snapshot": "before.json",
            }
        )
        acknowledged = []
        run_id = record.value["run_id"]
        record.event("scenario_started", scenario=scenario)
        if scenario == "WAL-01":
            for i in range(4):
                item = request(run_id, i, amount=100 + i)
                require(not apply(config, item)["replayed"], "Unexpected replay.")
                acknowledged.append(item)
                record.event("acknowledged", request=item)
            state = snapshot(config)
            require(apply(config, acknowledged[0])["replayed"], "Idempotent retry failed.")
            try:
                apply(config, request(run_id, 100, amount=2**63 - 1))
            except transfers.Rejected:
                record.event("rejected", reason="insufficient funds")
            else:
                raise AssertionError("Invalid transfer unexpectedly committed.")
            require(snapshot(config) == state, "Retry or rejection changed committed state.")
        elif scenario in {"CR-01", "CR-03"}:
            modes = ("graceful", "abrupt") if scenario == "CR-01" else ("after-driver-ack",)
            for index, mode in enumerate(modes):
                item = request(run_id, index)
                process, pipe = launch(config, [item], mode)
                children.append((process, pipe))
                ready, warmup = wait_ready(process, pipe, record)
                require(not warmup, "Unexpected warmup.")
                if scenario == "CR-01":
                    assert_open(config, ready)
                    require(snapshot(config) == before, "Uncommitted changes became visible.")
                    messages = finish_child(process, pipe, record, "abort")
                    require(
                        process.exitcode == (0 if mode == "graceful" else 73),
                        "Unexpected client termination.",
                    )
                    assert_client_gone(config, ready["backend_pid"])
                    require(snapshot(config) == before, "Aborted client changed committed state.")
                    observed = messages[-1]["event"] if messages else "response_not_delivered"
                    record.value["commit_outcomes"].append(
                        commit_outcome(
                            item["transfer_id"],
                            observed,
                            "commit_not_sent",
                            False,
                            False,
                            "rolled_back",
                        )
                    )
                else:
                    require(
                        ready["driver_ack_received"], "Driver acknowledgement was not observed."
                    )
                    finish_child(process, pipe, record, "exit")
                    require(process.exitcode == 74, "Expected client exit was not observed.")
                    require(apply(config, item)["replayed"], "Original UUID did not reconcile.")
                    acknowledged.append(item)
                    record.value["commit_outcomes"].append(
                        commit_outcome(
                            item["transfer_id"],
                            "response_not_delivered",
                            "commit_ack_observed",
                            True,
                            True,
                            "committed",
                        )
                    )
                    record.value["known_limitations"].append(
                        "Real child termination after driver ACK but before caller response; "
                        "not a reproduced PostgreSQL-to-driver lost ACK."
                    )
        elif scenario in DESTRUCTIVE_SCENARIOS:
            rng = random.Random(record.value["synthetic_seed"])
            pending = []
            if scenario == "CR-LOAD":
                for worker in range(2):
                    items = [
                        request(
                            run_id,
                            worker * 100 + i,
                            source=worker * 2 + 1,
                            destination=worker * 2 + 2,
                            amount=rng.randint(1, 100),
                        )
                        for i in range(11)
                    ]
                    child = launch(config, items, "crash")
                    children.append(child)
                    pending.append(items[-1])
                for process, pipe in children:
                    ready, warmup = wait_ready(process, pipe, record)
                    assert_open(config, ready)
                    acknowledged.extend(warmup)
            else:
                for i in range(3):
                    item = request(run_id, i, amount=rng.randint(1, 100))
                    apply(config, item)
                    acknowledged.append(item)
                    record.event("acknowledged", request=item)
            pre_crash = snapshot(config)
            check_extension(before, pre_crash, acknowledged)
            record.save("pre-crash.json", pre_crash)
            record.save("wal-pre-crash.json", inspect_wal(config))
            record.value["pre_failure_snapshot"] = "pre-crash.json"
            since = datetime.now(UTC).isoformat()
            record.event(
                "fault_requested", argv=["docker", "kill", "--signal", "SIGKILL", container]
            )
            fault = inject(config, container, cluster, execute=execute)
            record.save("fault.json", fault)
            record.event("fault_completed", exit_code=0)
            outcomes = []
            for process, pipe in children:
                outcomes.extend(finish_child(process, pipe, record, "continue"))
                require(process.exitcode == 0, "Owned workload client exited unexpectedly.")
            recover(config, target, record, since)
            recovered = snapshot(config)
            record.save("recovered-before-reconciliation.json", recovered)
            require(recovered == pre_crash, "Acknowledged state changed during crash recovery.")
            for item in pending:
                result = apply(config, item)
                require(not result["replayed"], "Unsent COMMIT unexpectedly persisted.")
                require(apply(config, item)["replayed"], "Reconciliation duplicated a transfer.")
                acknowledged.append(item)
                record.event("reconciled_same_uuid", request=item, committed_on_retry=True)
                observed = next(
                    (
                        m
                        for m in outcomes
                        if m.get("request", {}).get("transfer_id") == item["transfer_id"]
                    ),
                    {},
                )
                classification = commit_outcome(
                    item["transfer_id"],
                    observed.get("event", "response_not_delivered"),
                    "no_commit_before_fault",
                    observed.get("commit_sent"),
                    observed.get("driver_ack_received", False),
                    "committed",
                )
                classification.update(
                    commit_sent_before_fault=False, postgres_effect_before_retry="rolled_back"
                )
                record.value["commit_outcomes"].append(classification)
            record.value["workload"] = {
                "workers": 2 if pending else 1,
                "attempted_before_crash": len(acknowledged),
                "acknowledged_before_crash": len(acknowledged) - len(pending),
                "unknown": sum(m["event"] == "unknown" for m in outcomes),
                "rejected": sum(m["event"] == "rejected" for m in outcomes),
                "reconciled": len(pending),
                "seed": record.value["synthetic_seed"],
            }
            record.value["known_limitations"].extend(
                [
                    "Container SIGKILL does not simulate power loss, disk failure "
                    "or lost kernel caches.",
                    "Workload final COMMITs were gated before send; "
                    "actual ambiguous network ACK loss "
                    "was not reproduced.",
                ]
            )
        after = snapshot(config)
        check_extension(before, after, acknowledged)
        integrity = verify(config)
        require(integrity["ok"], "Post-scenario integrity failed.")
        wal_after = inspect_wal(config)
        record.save("after.json", after)
        record.save("wal-after.json", wal_after)
        delta = lsn_number(wal_after["positions"]["insert_lsn"]) - lsn_number(
            wal_before["positions"]["insert_lsn"]
        )
        require(delta >= 0 and (scenario != "WAL-01" or delta > 0), "Unexpected WAL position.")
        record.value.update(
            {
                "integrity_verification": integrity,
                "post_recovery_snapshot": "after.json",
                "acknowledged_transfer_uuids": [x["transfer_id"] for x in acknowledged],
                "lsn_observations": {
                    "before": wal_before["positions"],
                    "after": wal_after["positions"],
                    "cluster_insert_lsn_delta_bytes": delta,
                },
            }
        )
    except BaseException as error:
        failure = error
    finally:
        for process, _pipe in children:
            try:
                process.cleanup()
            except Exception as cleanup_error:
                record.value.setdefault("cleanup_errors", []).append(type(cleanup_error).__name__)
                if failure is None:
                    failure = cleanup_error
                else:
                    failure.add_note(f"Owned client cleanup failed: {type(cleanup_error).__name__}")
    if failure is None:
        try:
            current_deadline().check()
        except DeadlineExpired as error:
            failure = error
    if failure is not None:
        expired = False
        try:
            current_deadline().check()
        except DeadlineExpired:
            expired = True
        status = (
            "inconclusive"
            if expired or isinstance(failure, (DeadlineExpired, CleanupIncomplete))
            else "failed"
        )
        try:
            record.event("scenario_failed", error_type=type(failure).__name__)
            record.finish(status)
        except Exception as publication_error:
            failure.add_note(f"Evidence publication failed: {type(publication_error).__name__}")
            record.note_incomplete(failure, publication_error)
        raise failure
    try:
        record.finish("passed")
    except PublicationError as publication_error:
        record.note_incomplete(None, publication_error)
        raise
    return record.folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["inspect", "dry-run", "WAL-01", "CR-01", "CR-02", "CR-03", "CR-LOAD"]
    )
    parser.add_argument("--env-file", type=Path, default=Path(".local/phase2/.env"))
    parser.add_argument("--evidence-dir", type=Path, default=Path("docs/evidence/phase2/runs"))
    parser.add_argument("--allow-sigkill", action="store_true")
    parser.add_argument("--container-id")
    parser.add_argument("--cluster-id")
    args = parser.parse_args()
    config = Config.load(args.env_file)
    if args.action in SCENARIOS:
        folder = run_scenario(
            config,
            args.action,
            args.evidence_dir,
            execute=args.allow_sigkill,
            container=args.container_id,
            cluster=args.cluster_id,
        )
        print(json_text({"scenario": args.action, "status": "passed", "evidence": str(folder)}))
        return folder
    with deadline_scope(30):
        return _dispatch(args, config)


def _dispatch(args, config):
    if args.action == "inspect":
        print(json_text(inspect_wal(config)))
    elif args.action == "dry-run":
        import json

        target = json.loads(receipt_path(config).read_text())
        print(json_text(inject(config, target["container_id"], target["cluster_identifier"])))


if __name__ == "__main__":
    main()
