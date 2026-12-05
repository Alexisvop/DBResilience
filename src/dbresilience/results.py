"""Normalized, schema-validated experiment results built from committed evidence.

`results/catalog.json` holds the hand-maintained verdicts. The run records are derived
deterministically from `docs/evidence/` (Phase 2, PITR and replication runs) and include
the SHA-256 of every source artifact. Missing measurements stay `null` ("Not measured"),
never zero. Output: `results/runs/<scenario>/<run>.json` and `results/results.json`.
"""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
SCHEMA = json.loads((RESULTS / "schema.json").read_text())
EVIDENCE = ROOT / "docs/evidence"
PITR_COMMIT = "ce3548b63167238058e1ba1bdce33a23a50a0093"
REPL_COMMIT = "89923649545776a4de7e46beaa55fea08096b1c1"
UNCOMMITTED = "run from an uncommitted working tree; evidence committed in {commit}"


class ResultError(ValueError):
    pass


# ---------------------------------------------------------------- minimal JSON Schema subset
TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "null": type(None),
}


def _is(value, kind):
    if kind == "integer":
        return type(value) is int
    if kind == "number":
        return type(value) in (int, float)
    return type(value) is TYPES[kind]


def validate(value, schema, path="$", root=None):
    """Supports type, enum, const, required, properties, additionalProperties, items,
    minItems, pattern, minimum and local $ref; enough for results/schema.json."""
    root = schema if root is None else root
    if "$ref" in schema:
        name = schema["$ref"].removeprefix("#/$defs/")
        return validate(value, root["$defs"][name], path, root)
    kinds = schema.get("type")
    if kinds is not None:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if not any(_is(value, kind) for kind in kinds):
            raise ResultError(f"{path}: expected {kinds}")
    if "const" in schema and value != schema["const"]:
        raise ResultError(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise ResultError(f"{path}: {value!r} not in enum")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        raise ResultError(f"{path}: does not match {schema['pattern']}")
    if _is(value, "number") and "minimum" in schema and value < schema["minimum"]:
        raise ResultError(f"{path}: below minimum")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                raise ResultError(f"{path}: missing {key}")
        properties = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                validate(item, properties[key], f"{path}.{key}", root)
            elif extra is False:
                raise ResultError(f"{path}: unexpected {key}")
            elif isinstance(extra, dict):
                validate(item, extra, f"{path}.{key}", root)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise ResultError(f"{path}: too few items")
        for index, item in enumerate(value):
            validate(item, schema.get("items", {}), f"{path}[{index}]", root)


# ---------------------------------------------------------------- helpers
def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def artifacts(*paths):
    return [{"path": str(p.relative_to(ROOT)), "sha256": sha256(p)} for p in sorted(paths)]


def m(name, value, unit, definition):
    return {"name": name, "value": value, "unit": unit, "definition": definition}


def record(**fields):
    base = {
        "schema_version": 1,
        "started_at_utc": None,
        "finished_at_utc": None,
        "postgres_version": None,
        "tooling": {},
        "source_commit": None,
        "working_tree_dirty": None,
        "status_reason": None,
        "failure_method": None,
        "target": None,
        "integrity_checks": {},
        "checks": {},
        "measurements": [],
        "notes": [],
    }
    return base | fields


def utc(value):
    """Normalize an ISO timestamp to the `...Z` form used by the schema."""
    return None if value is None else value.replace("+00:00", "Z")


def load(path):
    return json.loads(path.read_text())


# ---------------------------------------------------------------- Phase 2
def phase2_runs():
    runs = []
    for directory in sorted((EVIDENCE / "phase2/runs").iterdir()):
        r = load(directory / "result.json")
        acknowledged = r.get("acknowledged_transfer_uuids") or []
        runs.append(
            record(
                scenario_id=r["scenario_id"],
                run_id=r["run_id"],
                phase=2,
                started_at_utc=utc(r.get("utc_timestamp")),
                finished_at_utc=utc(r.get("finished_at_utc")),
                postgres_version=r.get("postgres_version"),
                tooling={"image_digest": r.get("docker_image_digest")},
                source_commit=r.get("git_commit_sha"),
                working_tree_dirty=r.get("working_tree_dirty"),
                status=r["status"],
                failure_method=r.get("failure_method"),
                integrity_checks=r.get("integrity_verification") or {},
                measurements=[
                    m(
                        "acknowledged_transfers",
                        len(acknowledged),
                        "count",
                        "client-acknowledged synthetic transfers in the run",
                    ),  # fmt: skip
                    m("recovery_duration", None, "ms", "not recorded by this run"),
                ],
                notes=list(r.get("known_limitations") or [])
                + ["Raw run status; see the scenario verdict for the current assessment."],
                artifacts=artifacts(*[p for p in directory.iterdir() if p.is_file()]),
            )
        )
    return runs


# ---------------------------------------------------------------- PITR (Phase 3)
def pitr_runs():
    base = EVIDENCE / "pitr"
    version = load(base / "up.json")["output"]["settings"]["version"]
    backup = load(base / "backup.json")["output"]
    common = {
        "phase": 3,
        "postgres_version": version,
        "tooling": {"pgbackrest": "2.60.0", "image": "dbresilience-pitr:pg18.6-pgbackrest2.60.0"},
        "working_tree_dirty": True,
    }
    note = UNCOMMITTED.format(commit=PITR_COMMIT)
    runs = []

    def make(scenario, name, extra_files, measures, *, target=None, method=None):
        raw = load(base / f"{name}.json")
        output = raw.get("output") or {}
        evaluation = output.get("evaluation") or {}
        status = raw["status"] if raw["status"] in ("passed", "failed") else "failed"
        runs.append(
            record(
                scenario_id=scenario,
                run_id=raw["run_id"],
                started_at_utc=raw["started_utc"],
                finished_at_utc=raw["finished_utc"],
                status=status,
                status_reason=raw.get("error"),
                failure_method=method,
                target=target,
                integrity_checks=output.get("integrity") or {},
                checks=evaluation.get("checks") or {},
                measurements=measures(output),
                notes=[note],
                artifacts=artifacts(base / f"{name}.json", *[base / f for f in extra_files]),
                **common,
            )
        )

    rto_keys = (
        ("restore_seconds", "pgBackRest restore duration"),
        ("startup_seconds", "server start until replay paused at the target"),
        ("total_rto_seconds", "recovery decision until validated integrity (monotonic)"),
    )

    def rto(output):
        values = output.get("rto") or {}
        return [m(k, values.get(k), "s", d) for k, d in rto_keys]

    def bk01(output):
        backup_measures = [
            m("backup_seconds", backup["backup_seconds"], "s", "full backup duration"),
            m("backup_size", backup["size"], "bytes", "database size reported by pgBackRest"),
            m("repository_size", backup["repository_size"], "bytes", "compressed size in repo"),
        ]
        return backup_measures + rto(output)

    target_bk = f"backup {backup['label']}, --type=immediate"
    make("BK-01", "bk01-1", ["bk01-1-restore.txt"], bk01, target=target_bk)
    make("BK-01", "bk01-2", ["bk01-2-restore.txt", "bk01-2-server-log.txt", "backup.json"],
         bk01, target=target_bk)  # fmt: skip

    def pitr01(output):
        rpo = output.get("rpo") or {}
        return [
            m("excluded_acknowledged_transfers", rpo.get("excluded_acknowledged_count"),
              "count", "acknowledged transfers after the restore point (batch B), by design"),
            m("ack_window", rpo.get("ack_window_seconds"), "s",
              "client-ACK window of excluded transfers; not exact commit-time loss"),
        ] + rto(output)  # fmt: skip

    point = load(base / "pitr01.json")["output"]["restore_point"]
    make("PITR-01", "pitr01", ["pitr01-1-restore.txt", "pitr01-1-server-log.txt"], pitr01,
         target=f"restore point {point}", method="synthetic TRUNCATE on the primary")  # fmt: skip

    def pitr02(output):
        evaluation = output.get("evaluation") or {}
        return [
            m("server_exit_code", output.get("exit_code"), "code", "recovery server exit"),
            m("read_only_window_before_failure", evaluation.get("read_only_window_before_failure"),
              "boolean", "hot standby accepted read-only connections before the FATAL"),
        ]  # fmt: skip

    for name, files in (
        ("pitr02-1", ["pitr02-1-restore.txt", "pitr02-1-server-log.txt"]),
        ("pitr02-2", ["pitr02-2-restore.txt", "pitr02-2-server-log.txt"]),
    ):
        make("PITR-02", name, files, pitr02, target=f"restore point {point}",
             method="one WAL segment deleted from a disposable repository copy")  # fmt: skip

    def archive(output):
        before, during, after = (output[k] for k in ("archiver_before", "archiver_during",
                                                      "archiver_after"))  # fmt: skip
        return [
            m("failed_count_increase", during["failed_count"] - before["failed_count"], "count",
              "pg_stat_archiver failures while the archive was unwritable"),
            m("archived_count_increase_while_failing",
              during["archived_count"] - before["archived_count"], "count",
              "must be 0: no false success"),
        ]  # fmt: skip

    make("ARCH-FAIL", "archive-fail", ["archive-fail-primary-log.txt"], archive,
         method="archive directories made unwritable inside the primary")  # fmt: skip
    return runs


# ---------------------------------------------------------------- replication (Phase 4)
def replication_runs():
    base = EVIDENCE / "replication"
    note = UNCOMMITTED.format(commit=REPL_COMMIT)
    common = {
        "phase": 4,
        "tooling": {"image": "dbresilience-repl:pg18.6", "replication": "asynchronous"},
        "working_tree_dirty": True,
    }
    runs = []

    def make(scenario, name, extra, measures, *, method=None):
        raw = load(base / f"{name}.json")
        output = raw.get("output") or {}
        integrity = output.get("integrity") or {}
        runs.append(
            record(
                scenario_id=scenario,
                run_id=raw["run_id"],
                started_at_utc=raw["started_utc"],
                finished_at_utc=raw["finished_utc"],
                status=raw["status"] if raw["status"] in ("passed", "failed") else "failed",
                status_reason=raw.get("error"),
                failure_method=method,
                integrity_checks=integrity,
                checks=(output.get("evaluation") or {}).get("checks") or {},
                measurements=measures(output),
                notes=[note, "postgres_version not captured by the run; image pins 18.6"],
                artifacts=artifacts(base / f"{name}.json", *[base / f for f in extra]),
                **common,
            )
        )

    def repl01(output):
        visibility = [v for v in output.get("visibility_seconds") or [] if v is not None]
        lag = output.get("lag") or {}
        return [
            m("visibility_min", min(visibility, default=None), "s",
              "primary ACK until the transfer is visible on the standby"),
            m("visibility_max", max(visibility, default=None), "s", "same, maximum of the run"),
            m("paused_replay_lag", lag.get("replay_lag_bytes"), "bytes",
              "received minus replayed WAL while replay was paused"),
            m("catch_up", lag.get("caught_up_seconds"), "s", "replay resume until caught up"),
        ]  # fmt: skip

    for name in ("repl01-1", "repl01-2"):
        make("REPL-01", name, ["standby-log.txt"], repl01)

    def repl02(output):
        rto, rpo, load_ = output["rto"], output["rpo"], output["load"]
        return [
            m("acknowledged_transfers", load_["acknowledged"], "count", "ACKed before the kill"),
            m("excluded_acknowledged_transfers", rpo["excluded_acknowledged_count"], "count",
              "ACKed transfers missing on the promoted standby (observed RPO)"),
            m("uncertain_transfers", load_["uncertain"], "count", "commit outcome unknown"),
            m("timeline_after", output["timeline"]["after"], "id", "new primary timeline"),
            m("kill_to_fenced", rto["kill_to_fenced_seconds"], "s", "includes a 1 s pause"),
            m("fenced_to_drained", rto["fenced_to_drained_seconds"], "s", "replay drain"),
            m("drained_to_promoted", rto["drained_to_promoted_seconds"], "s",
              "mostly the 3 s reachability-probe timeout; pg_promote about 0.12 s"),
            m("promoted_to_first_write", rto["promoted_to_first_write_seconds"], "s",
              "first validated write on the new primary"),
            m("total_rto", rto["total_rto_seconds"], "s",
              "kill decision until validated write; excludes failure detection"),
        ]  # fmt: skip

    make("REPL-02", "repl02", ["standby-log.txt", "primary-log-tail.txt"], repl02,
         method="docker kill -s KILL of the primary under synthetic load")  # fmt: skip
    make("REPL-03", "repl03", [], lambda o: [], method="promotion attempted with primary alive")
    return runs


# ---------------------------------------------------------------- assembly
def build():
    """Return {relative path: JSON text} for every generated file, validated."""
    catalog = load(RESULTS / "catalog.json")
    runs = phase2_runs() + pitr_runs() + replication_runs()
    files = {}
    by_scenario = {}
    for run in sorted(runs, key=lambda r: (r["scenario_id"], r["started_at_utc"] or "",
                                           r["run_id"])):  # fmt: skip
        validate(run, SCHEMA["$defs"]["run"], root=SCHEMA)
        by_scenario.setdefault(run["scenario_id"], []).append(run)
        path = f"results/runs/{run['scenario_id']}/{run['run_id']}.json"
        files[path] = json.dumps(run, indent=2, sort_keys=True) + "\n"
    ids = {s["id"] for s in catalog["scenarios"]}
    unknown = set(by_scenario) - ids
    if unknown:
        raise ResultError(f"runs without a catalog scenario: {sorted(unknown)}")
    scenarios = [s | {"runs": by_scenario.get(s["id"], [])} for s in catalog["scenarios"]]
    for scenario in scenarios:
        for link in scenario["evidence"]:
            if not (ROOT / link).exists():
                raise ResultError(f"{scenario['id']}: missing evidence {link}")
    aggregate = {
        "schema_version": 1,
        "project": "DBResilience",
        "data": "synthetic",
        "note": catalog["note"],
        "scenarios": scenarios,
    }
    validate(aggregate, SCHEMA)
    files["results/results.json"] = json.dumps(aggregate, indent=2, sort_keys=True) + "\n"
    return files


def stale(files):
    """Generated paths whose committed content differs, plus unexpected extra run files."""
    differing = [p for p, text in files.items() if not (ROOT / p).exists()
                 or (ROOT / p).read_text() != text]  # fmt: skip
    present = {str(p.relative_to(ROOT)) for p in (RESULTS / "runs").rglob("*.json")}
    return sorted(differing + sorted(present - set(files)))
