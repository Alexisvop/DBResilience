"""Read-only comparisons with the privately captured pre-experiment protected-resource state."""

import hashlib
import json
import subprocess
from pathlib import PurePosixPath

from dbresilience.config import Config, ConfigurationError
from dbresilience.crash_safety import require, verify_target
from dbresilience.database import connect
from dbresilience.experiment_evidence import json_text, snapshot, snapshot_hash
from dbresilience.integrity import verify
from dbresilience.safety import ROOT, assert_container

PHASE1_BASELINE = "a390c8da9a31dd3f1871b637493d6f59d1545195"
PHASE1_CORE = {
    "compose.yaml",
    "infra/postgres/001-bootstrap.sh",
    "requirements.lock",
    "src/dbresilience/transfers.py",
    "src/dbresilience/integrity.py",
}


def baseline_git(root, *args):
    try:
        return subprocess.check_output(
            ["git", "--no-optional-locks", *args], cwd=root, stderr=subprocess.PIPE
        )
    except (OSError, subprocess.CalledProcessError):
        raise ConfigurationError("Cannot read the approved Phase 1 Git baseline.") from None


def verify_phase1_files(root=ROOT):
    """Compare the original protected selection with a fixed commit, including committed edits."""
    raw = baseline_git(root, "ls-tree", "-r", "-z", "--name-only", PHASE1_BASELINE)
    try:
        require(raw.endswith(b"\0"), "Missing or malformed Phase 1 baseline tree.")
        paths = raw[:-1].decode("utf-8").split("\0")
        require(
            len(set(paths)) == len(paths)
            and all(
                path
                and not PurePosixPath(path).is_absolute()
                and ".." not in PurePosixPath(path).parts
                and str(PurePosixPath(path)) == path
                for path in paths
            ),
            "Malformed paths in the Phase 1 baseline tree.",
        )
    except UnicodeDecodeError:
        raise ConfigurationError("Invalid encoding in the Phase 1 baseline tree.") from None
    require(PHASE1_CORE <= set(paths), "Approved Phase 1 baseline is missing protected core files.")
    protected = [
        path
        for path in paths
        if (
            path in PHASE1_CORE or path.startswith(("docs/evidence/", "sql/", "tests/integration/"))
        )
        # This provenance README gained an intentional historical-manifest note in Phase 2.
        and path != "docs/evidence/sanitized/README.md"
    ]
    for path in protected:
        current = root / path
        require(
            current.is_file() and current.resolve() == current.absolute(),
            f"Protected Phase 1 file missing, non-regular or symlinked: {path}",
        )
        original = baseline_git(root, "cat-file", "blob", f"{PHASE1_BASELINE}:{path}")
        try:
            data = current.read_bytes()
        except OSError:
            raise ConfigurationError(f"Cannot read protected Phase 1 file: {path}") from None
        require(data == original, f"Protected Phase 1 file changed from {PHASE1_BASELINE}: {path}")
    return len(protected)


def main():
    unchanged = verify_phase1_files()
    master = ROOT / "PROJECT_SPEC.md"
    require(
        hashlib.sha256(master.read_bytes()).hexdigest()
        == "11b024e9b824ec168018505ac9b342bcda2475814c5e978034e8bf3bceaeb615",
        "Original master specification changed.",
    )
    baseline = json.loads((ROOT / ".local/phase2/protected-before.json").read_text())
    checks = {}
    for path in (ROOT / ".env", ROOT / ".local/fresh-phase1/.env"):
        config = Config.load(path)
        container = assert_container(config)
        template = (
            "{{json .Id}}\n{{json .State}}\n{{json .RestartCount}}\n"
            "{{json .Mounts}}\n{{json .Config.Labels}}"
        )
        values = subprocess.check_output(
            ["docker", "inspect", "--format", template, container], text=True
        )
        current = {
            "container": list(map(json.loads, values.splitlines())),
            "volume": json.loads(
                subprocess.check_output(["docker", "volume", "inspect", config.volume], text=True)
            ),
        }
        require(current == baseline[config.project], "Protected resource metadata changed.")
        checks[config.project] = {
            "container_id": current["container"][0],
            "state": current["container"][1]["Status"],
            "started_at": current["container"][1]["StartedAt"],
            "finished_at": current["container"][1]["FinishedAt"],
            "restart_count": current["container"][2],
            "volume": config.volume,
            "exact_container_and_volume_metadata_unchanged": True,
            "sql_snapshot_comparison": "NOT RUN: protected labs were already stopped at preflight",
        }
    config = Config.load(ROOT / ".local/phase2/.env")
    target = verify_target(config)
    with connect(config, admin=True) as conn:
        roles = conn.execute(
            "SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolreplication, "
            "rolbypassrls FROM pg_roles WHERE rolname IN "
            "('dbresilience_app','dbresilience_admin','dbresilience_owner') "
            "ORDER BY rolname"
        ).fetchall()
        version = conn.execute("SELECT version() AS version").fetchone()
    app = next(r for r in roles if r["rolname"] == "dbresilience_app")
    require(
        not any(v for k, v in app.items() if k != "rolname"), "Application privilege regression."
    )
    print(
        json_text(
            {
                "protected_resources": checks,
                "phase1_baseline_sha": PHASE1_BASELINE,
                "unchanged_phase1_files": unchanged,
                "master_unchanged": True,
                "phase2_target": target,
                "roles": roles,
                "version": version,
                "integrity": verify(config),
                "application_snapshot_sha256": snapshot_hash(snapshot(config)),
            }
        )
    )


if __name__ == "__main__":
    main()
