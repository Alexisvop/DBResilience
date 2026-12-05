"""Validate a new Phase 1 cluster, preserve the original lab, and retain all resources."""

import argparse
import datetime
import hashlib
import json
import os
import re
import socket
import subprocess
from dataclasses import replace
from pathlib import Path

from dbresilience.config import Config, ConfigurationError
from dbresilience.database import connect
from dbresilience.integrity import verify
from dbresilience.safety import POSTGRES_IMAGE, ROOT, assert_container, compose_command


def require(condition, message):
    if not condition:
        raise ConfigurationError(message)


def snapshot(config):
    with connect(config) as conn, conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return {
            table: conn.execute(f"SELECT * FROM lab.{table} ORDER BY 1,2").fetchall()
            for table in ("accounts", "transfers", "ledger_entries")
        }


def original_state(config):
    container = assert_container(config)
    template = "{{json .Id}}\n{{json .State.StartedAt}}\n{{json .RestartCount}}"
    values = subprocess.check_output(
        ["docker", "inspect", "--format", template, container], text=True
    ).splitlines()
    return {
        "container": list(map(json.loads, values)),
        "databases": {
            name: snapshot(replace(config, database=name))
            for name in ("dbresilience", "dbresilience_test")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    args = parser.parse_args()
    original = Config.load(ROOT / ".env")
    fresh = Config.load(args.env_file)
    folder = args.evidence_dir.resolve()
    require(folder.is_relative_to(ROOT), "Evidence must remain inside the project.")
    require(original.project == "dbresilience_lab", "Unexpected protected original identity.")
    require(
        fresh.project != original.project and fresh.port != original.port,
        "A fresh project and a different host port are required.",
    )
    require(fresh.env_file != original.env_file, "Separate private configuration is required.")
    original_secrets = {original.app_password, original.admin_password, original.token}
    fresh_secrets = {fresh.app_password, fresh.admin_password, fresh.token}
    require(
        len(fresh_secrets) == 3 and fresh_secrets.isdisjoint(original_secrets),
        "Fresh credentials and marker must be distinct from the original installation.",
    )
    folder.mkdir(parents=True, exist_ok=False)
    private_values = original_secrets | fresh_secrets

    def save(name, value):
        (folder / name).write_text(json.dumps(value, default=str, sort_keys=True, indent=2) + "\n")

    def run(name, command, *, env=None, expected=0):
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        output = result.stdout + result.stderr
        for secret in private_values:
            output = re.sub(re.escape(secret[:16]) + "[a-f0-9]*", "[REDACTED]", output)
        (folder / f"{name}.txt").write_text(output)
        record = dict(
            utc=datetime.datetime.now(datetime.UTC).isoformat(),
            argv=command,
            exit_code=result.returncode,
            expected_exit_code=expected,
            output=f"{name}.txt",
        )
        if env is not None:
            record["environment_overrides"] = {"DBR_ENV_FILE": env["DBR_ENV_FILE"]}
        with (folder / "commands.jsonl").open("a") as stream:
            stream.write(json.dumps(record) + "\n")
        print(json.dumps(record), flush=True)
        print(output, end="", flush=True)
        require(
            result.returncode == expected, f"Command failed: {name}; inspect sanitized evidence."
        )
        return result.stdout

    compose = compose_command(fresh)
    before_original = original_state(original)
    save("original-before.json", before_original)
    containers = run("containers-before", ["docker", "ps", "--all", "--format", "{{.Names}}"])
    existing_project = run(
        "project-before",
        [
            "docker",
            "ps",
            "--all",
            "--filter",
            f"label=com.docker.compose.project={fresh.project}",
            "--format",
            "{{.ID}}",
        ],
    )
    volumes = run("volumes-before", ["docker", "volume", "ls", "--format", "{{.Name}}"])
    networks = run("networks-before", ["docker", "network", "ls", "--format", "{{.Name}}"])
    require(
        not any(n.startswith(fresh.project + "-") for n in containers.splitlines()),
        "A container already exists for the proposed fresh identity.",
    )
    require(not existing_project.strip(), "The proposed Compose project already has a container.")
    require(fresh.volume not in volumes.splitlines(), "The fresh volume must not exist yet.")
    require(f"{fresh.project}_lab" not in networks.splitlines(), "Fresh network already exists.")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", fresh.port))
    config = json.loads(run("compose-rendered", [*compose, "config", "--format", "json"]))
    service = config["services"]["postgres"]
    require(
        config["name"] == fresh.project and set(config["services"]) == {"postgres"},
        "Unexpected Compose project or services.",
    )
    require(
        service["image"] == POSTGRES_IMAGE
        and service["labels"].get("org.dbresilience.scope") == "phase1",
        "Unexpected pinned image or service scope.",
    )
    require(
        config["volumes"]["pgdata"].get("name") == fresh.volume
        and not config["volumes"]["pgdata"].get("external"),
        "Unexpected volume resolution.",
    )
    require(
        service["ports"]
        == [
            {
                "mode": "ingress",
                "host_ip": "127.0.0.1",
                "target": 5432,
                "published": str(fresh.port),
                "protocol": "tcp",
            }
        ],
        "Unexpected published endpoint.",
    )
    require(
        service["environment"]["DBR_PROJECT"] == fresh.project
        and service["environment"]["DBR_LAB_TOKEN"] == fresh.token
        and service["environment"]["DBR_APP_PASSWORD"] == fresh.app_password
        and service["environment"]["POSTGRES_PASSWORD"] == fresh.admin_password,
        "Compose environment differs from the private verified configuration.",
    )
    require(
        [m["source"] for m in service["volumes"] if m["type"] == "volume"] == ["pgdata"],
        "Unexpected data volume source.",
    )
    expected_mounts = {
        ("volume", "pgdata", "/var/lib/postgresql", False),
        (
            "bind",
            str(ROOT / "infra/postgres/001-bootstrap.sh"),
            "/docker-entrypoint-initdb.d/001-bootstrap.sh",
            True,
        ),
        ("bind", str(ROOT / "sql"), "/opt/dbresilience/sql", True),
    }
    require(
        {
            (m["type"], m["source"], m["target"], m.get("read_only", False))
            for m in service["volumes"]
        }
        == expected_mounts,
        "Unexpected persistent or host mounts.",
    )
    run(
        "image-before",
        ["docker", "image", "inspect", "--format", "{{json .RepoDigests}}", service["image"]],
    )
    save(
        "preflight.json",
        dict(
            project=fresh.project,
            volume=fresh.volume,
            port=fresh.port,
            resources_absent=True,
            secrets_distinct=True,
            image=service["image"],
        ),
    )
    print("PREFLIGHT PASSED: no existing resource will be reused or recreated.", flush=True)
    run(
        "startup",
        [
            *compose,
            "up",
            "--detach",
            "--no-recreate",
            "--no-deps",
            "--wait",
            "--wait-timeout",
            "90",
            "postgres",
        ],
    )
    container = assert_container(fresh)
    save("empty-snapshot.json", snapshot(fresh))
    require(all(not rows for rows in snapshot(fresh).values()), "Fresh database is not empty.")
    with connect(fresh, admin=True) as conn, conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        runtime = conn.execute(
            "SELECT version(), current_user, current_database(), "
            "(SELECT system_identifier FROM pg_control_system()) AS cluster"
        ).fetchone()
        roles = conn.execute(
            "SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, "
            "rolreplication, rolbypassrls FROM pg_roles "
            "WHERE rolname LIKE 'dbresilience_%' ORDER BY rolname"
        ).fetchall()
    with connect(original, admin=True) as conn, conn.transaction():
        conn.execute("SET TRANSACTION READ ONLY")
        original_cluster = conn.execute(
            "SELECT system_identifier FROM pg_control_system()"
        ).fetchone()
    require(
        runtime["cluster"] != original_cluster["system_identifier"],
        "Cluster identity is not fresh.",
    )
    app = next(role for role in roles if role["rolname"] == "dbresilience_app")
    require(
        app["rolcanlogin"]
        and not any(
            app[k]
            for k in ("rolsuper", "rolcreatedb", "rolcreaterole", "rolreplication", "rolbypassrls")
        ),
        "Unexpected application privileges.",
    )
    save("runtime.json", dict(**runtime, roles=roles, container=container, image=service["image"]))
    run(
        "tcp-ready",
        [
            "docker",
            "exec",
            container,
            "pg_isready",
            "-h",
            "127.0.0.1",
            "-p",
            "5432",
            "-U",
            "dbresilience_admin",
            "-d",
            "dbresilience",
        ],
    )
    cli = [str(ROOT / ".venv/bin/dbresilience")]
    env = {**os.environ, "DBR_ENV_FILE": str(fresh.env_file)}
    key = "44444444-4444-4444-8444-444444444444"
    require(json.loads(run("seed", [*cli, "seed"], env=env)) == {"inserted": 10}, "Seed failed.")
    require(
        json.loads(run("seed-repeat", [*cli, "seed"], env=env)) == {"inserted": 0},
        "Seed changed rows.",
    )
    transfer = json.loads(run("transfer", [*cli, "transfer", "1", "2", "12345", key], env=env))
    require(
        transfer["state"] == "confirmed" and not transfer["replayed"], "Transfer not confirmed."
    )
    before_retry = snapshot(fresh)
    replay = json.loads(run("retry", [*cli, "transfer", "1", "2", "12345", key], env=env))
    require(
        replay["replayed"] and snapshot(fresh) == before_retry, "Retry duplicated or changed rows."
    )
    run(
        "insufficient",
        [*cli, "transfer", "1", "2", "100000", "55555555-5555-4555-8555-555555555555"],
        env=env,
        expected=2,
    )
    require(snapshot(fresh) == before_retry, "Rejected transfer changed committed data.")
    run("integrity", [*cli, "verify-integrity"], env=env)
    state = snapshot(fresh)
    require(
        [a["balance_cents"] for a in state["accounts"]] == [87655, 112345] + [100000] * 8,
        "Unexpected exact account balances.",
    )
    require(
        len(state["transfers"]) == 1 and len(state["ledger_entries"]) == 2,
        "Unexpected transfer or ledger count.",
    )
    require(
        [(e["account_id"], e["delta_cents"]) for e in state["ledger_entries"]]
        == [(1, -12345), (2, 12345)],
        "Incorrect double-entry ledger.",
    )
    require(verify(fresh)["ok"], "Integrity verification failed.")
    save("before-restart.json", state)
    require(assert_container(fresh) == container, "Fresh container changed before stop.")
    run("normal-stop", [*compose, "stop", "--timeout", "-1", "postgres"])
    require(assert_container(fresh) == container, "Fresh container changed while stopped.")
    run(
        "normal-start",
        [
            *compose,
            "up",
            "--detach",
            "--no-recreate",
            "--no-deps",
            "--wait",
            "--wait-timeout",
            "90",
            "postgres",
        ],
    )
    require(
        assert_container(fresh) == container and snapshot(fresh) == state, "Persistence mismatch."
    )
    save("after-restart.json", snapshot(fresh))
    after_original = original_state(original)
    save("original-after.json", after_original)
    require(after_original == before_original, "Original lab changed during fresh validation.")
    run("server-log", [*compose, "logs", "--no-color", "postgres"])
    save(
        "result.json",
        dict(
            status="passed",
            project=fresh.project,
            volume=fresh.volume,
            host_port=fresh.port,
            original_unchanged=True,
            integrity=verify(fresh),
            snapshot_sha256=hashlib.sha256(
                json.dumps(state, default=str, sort_keys=True).encode()
            ).hexdigest(),
            normal_restart_persistence=True,
            resources_retained=True,
        ),
    )
    print("FRESH INSTALL PASSED; original unchanged; new container and volume retained.")


if __name__ == "__main__":
    main()
