"""Create only an absent Phase 2 lab; refuse resource reuse and retain everything on failure."""

import json
import secrets
import shutil
import socket
from pathlib import Path

from dbresilience.compose_validation import validate_compose
from dbresilience.config import Config
from dbresilience.crash_safety import PORT, PROJECT, docker, enroll, require
from dbresilience.database import seed
from dbresilience.execution import deadline_scope
from dbresilience.experiment_evidence import json_text, snapshot
from dbresilience.integrity import verify
from dbresilience.private_paths import private_directory
from dbresilience.safety import POSTGRES_IMAGE, ROOT, compose_command


def start_lab(config, rendered):
    validate_compose(rendered, config)
    command = [
        *compose_command(config)[:-1],
        "-",
        "up",
        "--detach",
        "--no-recreate",
        "--no-deps",
        "--wait",
        "--wait-timeout",
        "90",
        "postgres",
    ]
    print("Startup argv:", json.dumps([s.replace(str(ROOT), ".") for s in command]), flush=True)
    # Start exactly the validated model, not a mutable Compose file read a second time.
    return docker(*command[1:], input_text=json.dumps(rendered))


def bootstrap(directory):
    path = directory.path / ".env"
    require(
        not path.exists() and not path.is_symlink(),
        "Phase 2 credentials already exist; do not recreate resources.",
    )
    for args in (
        ("ps", "--all", "--quiet", "--filter", f"label=com.docker.compose.project={PROJECT}"),
        ("ps", "--all", "--quiet", "--filter", f"name={PROJECT}"),
        ("volume", "ls", "--quiet", "--filter", f"name={PROJECT}"),
        ("network", "ls", "--quiet", "--filter", f"name={PROJECT}"),
    ):
        require(not docker(*args), "Experiment resources already exist; bootstrap refused.")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", PORT))
    memory_kib = int(
        next(
            line.split()[1]
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith("MemAvailable:")
        )
    )
    storage = docker("info", "--format", "{{.DockerRootDir}}")
    free = shutil.disk_usage(storage).free
    require(memory_kib >= 1024**2 and free >= 2 * 1024**3, "Insufficient memory or disk space.")
    image = json.loads(docker("image", "inspect", POSTGRES_IMAGE))[0]
    require(image["Architecture"] == "amd64", "This validated image must be amd64.")
    protected = [Config.load(ROOT / ".env"), Config.load(ROOT / ".local/fresh-phase1/.env")]
    old_secrets = {v for c in protected for v in (c.app_password, c.admin_password, c.token)}
    values = [secrets.token_hex(32) for _ in range(3)]
    require(len(set(values)) == 3 and set(values).isdisjoint(old_secrets), "Credentials overlap.")
    with directory.create_file(".env") as stream:
        stream.write(f"DBR_PHASE=2\nDBR_PROJECT={PROJECT}\nDBR_PORT={PORT}\n")
        for key, value in zip(
            ("DBR_APP_PASSWORD", "DBR_ADMIN_PASSWORD", "DBR_LAB_TOKEN"), values, strict=True
        ):
            stream.write(f"{key}={value}\n")
    config = Config.load(path)
    compose = compose_command(config)
    # Keep expanded environment secrets in memory only; never save Compose config output.
    rendered = json.loads(docker(*compose[1:], "config", "--format", "json"))
    validate_compose(rendered, config)
    print(
        json_text(
            {
                "preflight": "passed",
                "project": PROJECT,
                "volume": config.volume,
                "port": PORT,
                "image": POSTGRES_IMAGE,
                "memory_available_kib": memory_kib,
                "docker_storage_free_bytes": free,
            }
        ),
        flush=True,
    )
    directory.check()
    print(start_lab(config, rendered), flush=True)
    target = enroll(config)
    require(all(not rows for rows in snapshot(config).values()), "Fresh database is not empty.")
    require(
        seed(config)["inserted"] == 10 and seed(config)["inserted"] == 0,
        "Deterministic initialization failed.",
    )
    integrity = verify(config)
    require(
        integrity["ok"] and integrity["total_cents"] == 1000000,
        "Fresh initialization integrity failed.",
    )
    print(
        json_text(
            {
                "target": target,
                "integrity": integrity,
                "pg_waldump_version": docker(
                    "exec", target["container_id"], "pg_waldump", "--version"
                ),
            }
        )
    )


def main():
    with private_directory(ROOT, ".local", "phase2") as directory:
        with deadline_scope(180):
            bootstrap(directory)


if __name__ == "__main__":
    main()
