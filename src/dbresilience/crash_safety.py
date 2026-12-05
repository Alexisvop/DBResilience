"""Fail-closed identity checks for the single dedicated Phase 2 experiment target."""

import json
import re
import subprocess

from dbresilience.config import ConfigurationError
from dbresilience.database import connect
from dbresilience.execution import DeadlineExpired, bounded, run_command
from dbresilience.integrity import verify
from dbresilience.safety import POSTGRES_IMAGE, ROOT

PROJECT = "dbresilience_phase2_crash"
PORT = 55434
EXPERIMENT = "wal-crash"
PROTECTED = {"dbresilience_lab", "dbresilience_fresh_phase1_20261024"}
TEMPLATE = """{"id":{{json .Id}},"name":{{json .Name}},"image":{{json .Config.Image}},
"image_id":{{json .Image}},"labels":{{json .Config.Labels}},"mounts":{{json .Mounts}},
"ports":{{json .HostConfig.PortBindings}},"network_mode":{{json .HostConfig.NetworkMode}},
"networks":{{json .NetworkSettings.Networks}},"privileged":{{json .HostConfig.Privileged}},
"pid_mode":{{json .HostConfig.PidMode}},"restart":{{json .HostConfig.RestartPolicy}},
"state":{{json .State}}}"""


def require(condition, message):
    if not condition:
        raise ConfigurationError(message)


def docker(*args, input_text=None):
    try:
        result = run_command(
            ["docker", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            input=input_text,
        )
    except DeadlineExpired:
        raise
    except (OSError, subprocess.TimeoutExpired):
        raise ConfigurationError("Docker unavailable or timed out; action not confirmed.") from None
    require(result.returncode == 0, "Docker command failed; target state must be reverified.")
    return result.stdout.strip()


def check_config(config):
    require(
        config.phase == 2
        and config.project == PROJECT
        and config.port == PORT
        and config.project not in PROTECTED
        and config.volume == f"{PROJECT}_pgdata",
        "Only the exact isolated Phase 2 endpoint is allowed.",
    )


def validate_resources(config, data, volume, network, *, running):
    """Pure validation, also exercised with adversarial Docker responses."""
    check_config(config)
    labels = data.get("labels") or {}
    common = {
        "com.docker.compose.project": PROJECT,
        "org.dbresilience.scope": "phase2",
        "org.dbresilience.experiment": EXPERIMENT,
    }
    require(all(labels.get(k) == v for k, v in common.items()), "Container labels mismatch.")
    require(labels.get("com.docker.compose.service") == "postgres", "Service mismatch.")
    require(bool(re.fullmatch(r"[a-f0-9]{64}", data.get("id", ""))), "Full container ID required.")
    require(data.get("name") == f"/{PROJECT}-postgres-1", "Container name mismatch.")
    require(data.get("image") == POSTGRES_IMAGE, "Pinned image mismatch.")
    require(
        data.get("ports") == {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(PORT)}]},
        "Unexpected port or exposure.",
    )
    require(
        data.get("privileged") is False
        and data.get("pid_mode") == ""
        and data.get("restart", {}).get("Name") == "no",
        "Unsafe container options.",
    )
    require(
        data.get("network_mode") == f"{PROJECT}_lab"
        and set(data.get("networks", {})) == {f"{PROJECT}_lab"},
        "Network mismatch.",
    )
    expected = {
        "/var/lib/postgresql": ("volume", config.volume, True),
        "/docker-entrypoint-initdb.d/001-bootstrap.sh": (
            "bind",
            str(ROOT / "infra/postgres/phase2-bootstrap.sh"),
            False,
        ),
        "/opt/dbresilience/001-bootstrap.sh": (
            "bind",
            str(ROOT / "infra/postgres/001-bootstrap.sh"),
            False,
        ),
        "/opt/dbresilience/sql": ("bind", str(ROOT / "sql"), False),
    }
    mounts = data.get("mounts", [])
    require(len(mounts) == len(expected), "Unexpected mount count.")
    actual = {
        m.get("Destination"): (
            m.get("Type"),
            m.get("Name") if m.get("Type") == "volume" else m.get("Source"),
            m.get("RW"),
        )
        for m in mounts
    }
    require(actual == expected, "Unexpected volume or bind mount.")
    for resource, kind, name in (
        (volume, "volume", config.volume),
        (network, "network", f"{PROJECT}_lab"),
    ):
        tags = resource.get("Labels") or {}
        require(
            resource.get("Name") == name
            and all(tags.get(k) == v for k, v in common.items())
            and tags.get(f"com.docker.compose.{kind}") == ("pgdata" if kind == "volume" else "lab"),
            f"{kind} identity mismatch.",
        )
    require(
        volume.get("Driver") == "local" and not volume.get("Options"),
        "External or bind-backed volume rejected.",
    )
    require(network.get("Driver") == "bridge", "Network driver mismatch.")
    state = data.get("state", {})
    require(
        state.get("Status") in ({"running"} if running else {"running", "exited"})
        and not any(state.get(k) for k in ("Paused", "Restarting", "Dead")),
        "Ambiguous or disallowed container state.",
    )
    if state.get("Status") == "running":
        require(state.get("Health", {}).get("Status") == "healthy", "Container not healthy.")


@bounded(60)
def inspect_target(config, *, running=True):
    check_config(config)
    ids = docker(
        "ps",
        "--all",
        "--quiet",
        "--no-trunc",
        "--filter",
        f"label=com.docker.compose.project={PROJECT}",
    ).splitlines()
    require(len(ids) == 1, "Exactly one experiment container is required.")
    try:
        data = json.loads(docker("inspect", "--format", TEMPLATE, ids[0]))
        volume = json.loads(docker("volume", "inspect", config.volume))[0]
        network = json.loads(docker("network", "inspect", f"{PROJECT}_lab"))[0]
        validate_resources(config, data, volume, network, running=running)
        require(ids[0] == data["id"], "Container changed during inspection.")
    except ConfigurationError:
        raise
    except (ValueError, KeyError, IndexError, TypeError):
        raise ConfigurationError("Malformed or ambiguous Docker inspection.") from None
    return data, volume


@bounded(60)
def cluster_identity(config):
    with connect(config, admin=True) as conn:
        row = conn.execute(
            "SELECT system_identifier::text AS cluster_identifier, "
            "current_user AS role, inet_server_port() AS port, "
            "current_setting('data_directory') AS data_directory, "
            "current_setting('server_version_num')::int AS version "
            "FROM pg_control_system()"
        ).fetchone()
        require(
            row["role"] == "dbresilience_admin"
            and row["port"] == 5432
            and row["data_directory"] == "/var/lib/postgresql/18/docker"
            and 180000 <= row["version"] < 190000,
            "Server identity mismatch.",
        )
        return row["cluster_identifier"]


def receipt_path(config):
    return config.env_file.resolve().parent / "identity.json"


@bounded(60)
def enroll(config):
    """Called only immediately after verified empty-volume bootstrap; never overwrite."""
    data, volume = inspect_target(config)
    receipt = {
        "container_id": data["id"],
        "cluster_identifier": cluster_identity(config),
        "project": PROJECT,
        "volume": config.volume,
        "port": PORT,
        "image": data["image"],
        "image_id": data["image_id"],
        "volume_created_at": volume["CreatedAt"],
    }
    path = receipt_path(config)
    with path.open("x") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
    path.chmod(0o600)
    return receipt


@bounded(60)
def verify_target(config, *, running=True):
    data, volume = inspect_target(config, running=running)
    try:
        path = receipt_path(config)
        require(not path.is_symlink(), "Identity receipt must not be a symlink.")
        receipt = json.loads(path.read_text())
    except (OSError, ValueError):
        raise ConfigurationError("Missing or invalid enrolled target identity.") from None
    require(
        receipt
        == {
            "container_id": data["id"],
            "cluster_identifier": receipt.get("cluster_identifier"),
            "project": PROJECT,
            "volume": config.volume,
            "port": PORT,
            "image": data["image"],
            "image_id": data["image_id"],
            "volume_created_at": volume["CreatedAt"],
        }
        and isinstance(receipt.get("cluster_identifier"), str)
        and receipt["cluster_identifier"].isdigit(),
        "Enrolled resource identity changed.",
    )
    if data["state"]["Status"] == "running":
        require(cluster_identity(config) == receipt["cluster_identifier"], "Cluster changed.")
    return receipt


@bounded(60)
def fault_plan(config, expected_container, expected_cluster):
    target = verify_target(config)
    require(
        target["container_id"] == expected_container
        and target["cluster_identifier"] == expected_cluster,
        "Explicit target does not match enrolled experiment.",
    )
    result = verify(config)
    require(result["ok"] and result["accounts"] == 10, "Pre-crash integrity failed.")
    with connect(config) as conn:
        settings = conn.execute(
            "SELECT current_setting('fsync') AS fsync, "
            "current_setting('synchronous_commit') AS synchronous_commit, "
            "current_setting('full_page_writes') AS full_page_writes"
        ).fetchone()
    require(all(value == "on" for value in settings.values()), "Durability settings unsafe.")
    return {
        "target": target,
        "integrity": result,
        "settings": settings,
        "command": ["docker", "kill", "--signal", "SIGKILL", target["container_id"]],
    }


@bounded(60)
def inject(config, expected_container, expected_cluster, *, execute=False):
    require(type(execute) is bool, "Fault execution authorization must be an explicit boolean.")
    plan = fault_plan(config, expected_container, expected_cluster)
    if execute:
        # Full immutable ID, never resolve a mutable name at the destructive command boundary.
        require(verify_target(config) == plan["target"], "Target changed before fault execution.")
        plan["output"] = docker(*plan["command"][1:])
    plan["executed"] = execute
    return plan
