"""Read-only Docker identity checks before integration mutations or normal restart."""

import json
import subprocess
from pathlib import Path

from dbresilience.config import ConfigurationError

ROOT = Path(__file__).resolve().parents[2]
POSTGRES_IMAGE = (
    "postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc"
)
COMPOSE = [
    "docker",
    "compose",
    "--project-name",
    "dbresilience_lab",
    "--file",
    str(ROOT / "compose.yaml"),
]


def compose_command(config):
    return [
        "docker",
        "compose",
        "--project-name",
        config.project,
        "--env-file",
        str(config.env_file.resolve()),
        "--file",
        str(ROOT / ("compose.phase2.yaml" if config.phase == 2 else "compose.yaml")),
    ]


def docker_output(args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ConfigurationError("Docker lab identity check failed; no mutation allowed.")
    return result.stdout.strip()


def assert_container(config):
    if config.phase == 2:
        from dbresilience.crash_safety import verify_target

        return verify_target(config, running=False)["container_id"]
    container = docker_output([*compose_command(config), "ps", "--all", "--quiet", "postgres"])
    if not container or "\n" in container:
        raise ConfigurationError("Exactly one lab PostgreSQL container is required.")
    template = (
        "{{json .Config.Labels}}\n{{json .Mounts}}\n"
        "{{json .HostConfig.PortBindings}}\n{{json .Config.Image}}"
    )
    labels, mounts, ports, image = map(
        json.loads,
        docker_output(["docker", "inspect", "--format", template, container]).splitlines(),
    )
    if (
        labels.get("com.docker.compose.project") != config.project
        or labels.get("com.docker.compose.service") != "postgres"
        or labels.get("org.dbresilience.scope") != "phase1"
        or ports != {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(config.port)}]}
        or image != POSTGRES_IMAGE
        or not any(
            m.get("Type") == "volume"
            and m.get("Name") == config.volume
            and m.get("Destination") == "/var/lib/postgresql"
            for m in mounts
        )
        or any("docker.sock" in m.get("Source", "") for m in mounts)
    ):
        raise ConfigurationError("Container identity, image, port or volume does not match lab.")
    volume_labels = json.loads(
        docker_output(
            ["docker", "volume", "inspect", "--format", "{{json .Labels}}", config.volume]
        )
    )
    if (
        not isinstance(volume_labels, dict)
        or volume_labels.get("com.docker.compose.project") != config.project
        or volume_labels.get("com.docker.compose.volume") != "pgdata"
        or volume_labels.get("org.dbresilience.scope") != "phase1"
    ):
        raise ConfigurationError("Volume identity does not match the verified lab.")
    return container
