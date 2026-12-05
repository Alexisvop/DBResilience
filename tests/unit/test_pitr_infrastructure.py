"""Static consistency of the Phase 3 PITR infrastructure with the safety validators.

Text-level checks only: no Docker, no rendering of the Compose file (it would expand secrets).
"""

import re
from pathlib import Path

from dbresilience import backup_safety as safety

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = (ROOT / "compose.pitr.yaml").read_text()
INFRA = ROOT / "infra/pgbackrest"


def test_compose_identity_matches_validators():
    assert re.search(rf"^name: {safety.PROJECT}$", COMPOSE, re.M)
    assert f"x-image: &pitr-image {safety.IMAGE}" in COMPOSE
    for service, port in safety.PORTS.items():
        assert f'ports: ["127.0.0.1:{port}:5432"]' in COMPOSE, service
    for label, value in safety.labels("primary").items():
        if label.startswith("org.dbresilience.") and label != "org.dbresilience.role":
            assert f"{label}: {value}" in COMPOSE


def test_compose_publishes_only_loopback_and_never_mounts_host_paths():
    published = re.findall(r'"([0-9.]+):\d+:5432"', COMPOSE)
    assert published and set(published) == {"127.0.0.1"}
    assert "docker.sock" not in COMPOSE
    assert "privileged" not in COMPOSE
    mounts = re.findall(r"^\s+- ([^\s:]+):(/[^\s]*)$", COMPOSE, re.M)
    assert mounts, "expected named-volume mounts"
    assert all(not source.startswith((".", "/", "~")) for source, _ in mounts)


def test_recovery_service_cannot_silently_initialize_an_empty_cluster():
    recovery = COMPOSE.split("\n  recovery:\n", 1)[1]
    assert "entrypoint: [postgres]" in recovery
    assert "user: postgres" in recovery
    assert "archive_mode=off" in recovery
    assert "repository:/var/lib/pgbackrest:ro" in recovery
    assert "wal_archive:/var/lib/pgbackrest/archive:ro" in recovery
    assert "POSTGRES_PASSWORD" not in recovery


def test_build_context_excludes_private_material():
    rules = (ROOT / ".dockerignore").read_text().split()
    assert rules[rules.index("*")] == "*"
    allowed = [rule for rule in rules if rule.startswith("!")]
    assert allowed == ["!infra/pgbackrest/", "!infra/replication/", "!sql/001_schema.sql"]


def test_archive_and_backup_configuration_use_the_approved_stanza():
    postgres = (INFRA / "postgresql.conf").read_text()
    assert re.search(r"^archive_mode = on$", postgres, re.M)
    assert re.search(r"^wal_level = replica$", postgres, re.M)
    assert re.search(r"^fsync = on$", postgres, re.M)
    command = re.search(r"^archive_command = '(.+)'$", postgres, re.M).group(1)
    assert command == (
        f"pgbackrest --config=/etc/pgbackrest/pgbackrest.conf --stanza={safety.STANZA} "
        "archive-push %p"
    )
    for name, data in (
        ("pgbackrest.conf", safety.PRIMARY_DATA),
        ("recovery.conf", safety.RECOVERY_DATA),
    ):
        config = (INFRA / name).read_text()
        assert f"[{safety.STANZA}]" in config
        assert f"pg1-path={data}" in config
        assert f"repo1-path={safety.REPOSITORY}" in config


def test_only_the_local_postgres_os_user_maps_to_the_administrator():
    hba = [
        line.split()
        for line in (INFRA / "pg_hba.conf").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert ["local", "all", "dbresilience_admin", "peer", "map=pitr_backup"] in hba
    assert all(row[-1] == "scram-sha-256" for row in hba if row[0] == "host")
    assert not any("trust" in row for row in hba)
    ident = (INFRA / "pg_ident.conf").read_text().split("\n")
    assert [line.split() for line in ident if line and not line.startswith("#")] == [
        ["pitr_backup", "postgres", "dbresilience_admin"]
    ]


def test_dockerfile_pins_base_image_and_pgbackrest():
    dockerfile = (INFRA / "Dockerfile").read_text()
    assert re.search(r"^FROM postgres:18\.6-bookworm@sha256:[0-9a-f]{64}$", dockerfile, re.M)
    assert f"pgbackrest={safety.VERSION}-1.pgdg12+1" in dockerfile
    assert f"'pgBackRest {safety.VERSION}'" in dockerfile
    assert "init-pitr.sh /docker-entrypoint-initdb.d/" in dockerfile


def test_pitr02_services_have_no_network_and_never_write_the_original_repository():
    section = COMPOSE.split("\n  pitr02-copy:\n", 1)[1].split("\nnetworks:\n", 1)[0]
    copy, recover = section.split("\n  pitr02:\n", 1)
    for service in (copy, recover):
        assert "network_mode: none" in service
        assert "ports:" not in service
    assert "repository:/src/repository:ro" in copy
    assert "wal_archive:/src/archive:ro" in copy
    assert "pitr02_repository:/var/lib/pgbackrest:ro" in recover
    assert "- repository:" not in recover.replace("pitr02_repository", "")
