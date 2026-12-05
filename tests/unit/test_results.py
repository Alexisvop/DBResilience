"""Results schema, validator and consistency with the committed evidence and docs."""

import copy
import json
import re

import pytest

from dbresilience import results

FILES = results.build()
AGGREGATE = json.loads(FILES["results/results.json"])
BY_ID = {s["id"]: s for s in AGGREGATE["scenarios"]}


def test_committed_results_are_up_to_date():
    assert results.stale(FILES) == []


def test_failed_attempts_are_kept_and_raw_status_is_not_rewritten():
    assert [r["status"] for r in BY_ID["BK-01"]["runs"]] == ["failed", "passed"]
    assert [r["status"] for r in BY_ID["PITR-02"]["runs"]] == ["failed", "passed"]
    assert [r["status"] for r in BY_ID["REPL-01"]["runs"]] == ["failed", "passed"]
    # The recorded runs say passed; the documented assessment says NOT VERIFIED.
    load = BY_ID["CR-LOAD"]
    assert load["verdict"] == "NOT VERIFIED"
    assert {r["status"] for r in load["runs"]} == {"passed"}


def test_unmeasured_values_stay_null():
    for run in BY_ID["CR-02"]["runs"]:
        duration = [m for m in run["measurements"] if m["name"] == "recovery_duration"]
        assert duration and duration[0]["value"] is None


def test_every_artifact_hash_matches():
    for scenario in AGGREGATE["scenarios"]:
        for run in scenario["runs"]:
            for artifact in run["artifacts"]:
                assert results.sha256(results.ROOT / artifact["path"]) == artifact["sha256"]


def test_catalog_matches_the_experiment_catalog_document():
    doc = (results.ROOT / "docs/experiments.md").read_text()
    for scenario in AGGREGATE["scenarios"]:
        row = re.search(rf"^\| {re.escape(scenario['id'])}\b.*$", doc, re.M) or re.search(
            r"^\| TX-01–TX-05 .*$", doc, re.M
        )
        assert row, scenario["id"]
        verdict = scenario["verdict"]
        text = row.group(0)
        assert verdict in text, (scenario["id"], verdict, text)
        if verdict == "PASS":
            assert "PASS WITH LIMITATIONS" not in text and "NOT VERIFIED" not in text.split("|")[2]


def test_selected_measurements_match_the_evidence():
    repl02 = {m["name"]: m["value"] for m in BY_ID["REPL-02"]["runs"][0]["measurements"]}
    evidence = json.loads((results.EVIDENCE / "replication/repl02.json").read_text())["output"]
    assert repl02["total_rto"] == evidence["rto"]["total_rto_seconds"]
    assert (
        repl02["excluded_acknowledged_transfers"] == evidence["rpo"]["excluded_acknowledged_count"]
    )
    assert repl02["timeline_after"] == 2


@pytest.mark.parametrize(
    "mutate,message",
    [
        (lambda r: r.update(status="ok"), "not in enum"),
        (lambda r: r.update(extra=1), "unexpected extra"),
        (lambda r: r.pop("artifacts"), "missing artifacts"),
        (lambda r: r["measurements"][0].update(value="1.2"), "expected"),
        (lambda r: r["artifacts"][0].update(sha256="x"), "does not match"),
        (lambda r: r["artifacts"][0].update(path="/home/x"), "does not match"),
        (lambda r: r.update(started_at_utc="2026-12-05T10:00:00+00:00"), "does not match"),
    ],
)
def test_validator_rejects_bad_run_records(mutate, message):
    run = copy.deepcopy(BY_ID["REPL-02"]["runs"][0])
    mutate(run)
    with pytest.raises(results.ResultError, match=message):
        results.validate(run, results.SCHEMA["$defs"]["run"], root=results.SCHEMA)


def test_validator_type_rules():
    assert results._is(True, "boolean") and not results._is(True, "number")
    assert results._is(1, "number") and not results._is(1.5, "integer")
    with pytest.raises(results.ResultError, match="unknown verdict|not in enum"):
        bad = copy.deepcopy(AGGREGATE)
        bad["scenarios"][0]["verdict"] = "GREAT"
        results.validate(bad, results.SCHEMA)
