import importlib.util
import os
import stat
from pathlib import Path

import pytest

from dbresilience.config import ConfigurationError
from dbresilience.experiments import commit_outcome
from dbresilience.private_paths import private_directory
from dbresilience.redaction import sanitize_command, sanitize_text


@pytest.mark.parametrize(
    "client,supervisor,sent,ack,effect",
    [
        ("unknown", "commit_not_sent", False, False, "rolled_back"),
        ("response_not_delivered", "commit_not_sent", False, False, "rolled_back"),
        ("response_not_delivered", "commit_ack_observed", True, True, "committed"),
        ("unknown", "no_commit_before_fault", None, False, "committed"),
        ("rejected", "not_observed", False, False, "rolled_back"),
        ("aborted_before_commit", "commit_not_sent", False, False, "rolled_back"),
        ("acknowledged", "commit_ack_observed", True, True, "committed"),
        ("unknown", "not_observed", None, False, "not_observed"),
    ],
)
def test_observers_and_confirmed_database_effect_are_separate(
    client, supervisor, sent, ack, effect
):
    key = "11111111-2222-4333-8444-555555555555"
    result = commit_outcome(key, client, supervisor, sent, ack, effect)
    assert result == dict(
        transfer_id=key,
        client_observed_outcome=client,
        supervisor_observed_state=supervisor,
        commit_sent=sent,
        driver_ack_received=ack,
        postgres_effect_after_reconciliation=effect,
    )
    assert "unknown_to_supervisor" not in str(result)


@pytest.mark.parametrize(
    "client,supervisor,sent,ack,effect",
    [
        ("unknown", "commit_ack_observed", False, True, "committed"),
        ("unknown", "not_observed", True, True, "committed"),
        ("unknown", "commit_ack_observed", True, True, "rolled_back"),
        ("unknown", "unknown_to_supervisor", None, False, "not_observed"),
        ("invented", "not_observed", None, False, "not_observed"),
        ("unknown", "not_observed", "yes", False, "not_observed"),
    ],
)
def test_inconsistent_outcome_claims_are_rejected(client, supervisor, sent, ack, effect):
    with pytest.raises(ConfigurationError):
        commit_outcome("original-uuid", client, supervisor, sent, ack, effect)


@pytest.mark.parametrize(
    "argv,forbidden",
    [
        (["tool", "--password=synthetic-password"], ["synthetic-password"]),
        (["tool", "--header=Authorization: Bearer synthetic-token"], ["synthetic-token"]),
        (["tool", "Authorization: Bearer synthetic-token"], ["synthetic-token"]),
        (["tool", "https://synthetic-token@example.invalid/repo"], ["synthetic-token"]),
        (["tool", "https://example.invalid/?api_key=synthetic-token"], ["synthetic-token"]),
        (["tool", "--password", "synthetic-password"], ["synthetic-password"]),
        (["tool", "--api-key", "synthetic-api-key"], ["synthetic-api-key"]),
        (["tool", "--header", "Authorization: Bearer synthetic-token"], ["synthetic-token"]),
        (["env", "PGPASSWORD=synthetic-password", "tool"], ["synthetic-password"]),
        (["env", "DBR_LAB_TOKEN=synthetic-token", "tool"], ["synthetic-token"]),
        (["tool", "postgresql://owner:synthetic-password@localhost/lab"], ["synthetic-password"]),
        (
            ["tool", "host=localhost user=owner password='synthetic password' dbname=lab"],
            ["synthetic password"],
        ),
        (
            ["tool", "--dsn=postgresql://owner:synthetic-password@localhost/lab"],
            ["synthetic-password"],
        ),
        (
            ["tool", "--env-file", "/home/synthetic/.env.private"],
            ["/home/synthetic", ".env.private"],
        ),
        (["env", "DBR_ENV_FILE=.local/private/.env", "tool"], [".local/private/.env"]),
        (["tool", "/home/synthetic/private/config.json"], ["/home/synthetic"]),
        (["tool", ".local/private/credentials"], [".local/private"]),
        (["tool", "a" * 64], ["a" * 16]),
    ],
)
def test_argument_metadata_never_contains_synthetic_secrets_or_personal_paths(argv, forbidden):
    metadata, private = sanitize_command(
        argv, ["a" * 64], root=Path("/project"), home=Path("/home/synthetic")
    )
    text = str(metadata)
    assert all(value not in text for value in forbidden)
    assert metadata["argument_redactions"]
    assert argv[0] == metadata["argv"][0]
    # The originals are private in-memory inputs, never part of the public metadata.
    assert private


def test_argument_redactions_also_cover_values_echoed_to_output():
    argv = ["tool", "--password", "synthetic-password"]
    metadata, private = sanitize_command(argv, [], root=Path("/project"), home=Path("/home/person"))
    output = sanitize_text(
        "echoed synthetic-password", private, root=Path("/project"), home=Path("/home/person")
    )
    assert "synthetic-password" not in str(metadata) + output


def test_safe_reproducible_arguments_are_preserved():
    argv = [".venv/bin/python", "-m", "pytest", "tests/unit", "--maxfail=1"]
    metadata, _ = sanitize_command(argv, [], root=Path("/project"), home=Path("/home/person"))
    assert metadata == {"argv": argv, "argument_redactions": []}


def test_private_directory_and_file_are_exclusive_and_have_private_modes(tmp_path):
    with private_directory(tmp_path, ".local", "phase2") as directory:
        with directory.create_file(".env") as stream:
            stream.write("synthetic-only\n")
        with pytest.raises(FileExistsError):
            directory.create_file(".env")
    assert (tmp_path / ".local/phase2/.env").read_text() == "synthetic-only\n"
    assert stat.S_IMODE((tmp_path / ".local/phase2").stat().st_mode) == 0o700
    assert stat.S_IMODE((tmp_path / ".local/phase2/.env").stat().st_mode) == 0o600


@pytest.mark.parametrize("component", [".local", "phase2"])
def test_symlink_components_are_rejected_before_private_writes(tmp_path, component):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    if component == ".local":
        (root / ".local").symlink_to(outside, target_is_directory=True)
    else:
        (root / ".local").mkdir(mode=0o700)
        (root / ".local/phase2").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ConfigurationError), private_directory(root, ".local", "phase2"):
        pytest.fail("Unsafe path was opened")
    assert not list(outside.iterdir())


@pytest.mark.parametrize("component,mode", [("root", 0o777), (".local", 0o777), ("phase2", 0o755)])
def test_unsafe_parent_and_private_directory_permissions_are_rejected(tmp_path, component, mode):
    root = tmp_path / "project"
    root.mkdir()
    local = root / ".local"
    local.mkdir(mode=0o700)
    phase2 = local / "phase2"
    phase2.mkdir(mode=0o700)
    {"root": root, ".local": local, "phase2": phase2}[component].chmod(mode)
    with pytest.raises(ConfigurationError), private_directory(root, ".local", "phase2"):
        pytest.fail("Unsafe permissions were accepted")
    assert not list(phase2.iterdir())


def test_foreign_ownership_is_rejected_without_changing_real_ownership(tmp_path, monkeypatch):
    from dbresilience import private_paths

    monkeypatch.setattr(private_paths.os, "getuid", lambda: tmp_path.stat().st_uid + 1)
    with pytest.raises(ConfigurationError), private_directory(tmp_path, ".local", "phase2"):
        pytest.fail("Unexpected ownership was accepted")
    assert not (tmp_path / ".local").exists()


def test_parent_replacement_does_not_redirect_private_file_creation(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    with private_directory(tmp_path, ".local", "phase2") as directory:
        directory.path.rename(tmp_path / ".local/retained-original")
        directory.path.symlink_to(outside, target_is_directory=True)
        with pytest.raises(ConfigurationError):
            directory.create_file(".env")
    assert not list(outside.iterdir())
    assert not (tmp_path / ".local/retained-original/.env").exists()


def test_existing_symlink_file_is_not_followed_or_overwritten(tmp_path):
    target = tmp_path / "untouched"
    target.write_text("synthetic original")
    with private_directory(tmp_path, ".local", "phase2") as directory:
        (directory.path / ".env").symlink_to(target)
        with pytest.raises(FileExistsError):
            directory.create_file(".env")
    assert target.read_text() == "synthetic original"


@pytest.mark.parametrize("part", ["..", "", "/outside", "nested/path"])
def test_malformed_private_path_components_fail_closed(tmp_path, part):
    with pytest.raises(ConfigurationError), private_directory(tmp_path, part):
        pytest.fail("Malformed path was accepted")
    assert not list(tmp_path.iterdir())


def test_recorder_redacts_actual_synthetic_command_metadata_and_echo(tmp_path, monkeypatch):
    import json
    import sys

    spec = importlib.util.spec_from_file_location(
        "recorder_under_test",
        Path(__file__).resolve().parents[2] / "scripts/record_phase2_command.py",
    )
    recorder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recorder)
    monkeypatch.setattr(recorder, "ROOT", tmp_path)
    secret = "synthetic-argument-credential"
    command = [sys.executable, "-c", "import sys; print(sys.argv[-1])", "--password", secret]
    assert recorder.main(["synthetic", *command]) == 0
    public = next((tmp_path / "docs/evidence/phase2-corrections/commands").iterdir())
    assert secret not in (public / "command.json").read_text()
    assert secret not in (public / "output.txt").read_text()
    metadata = json.loads((public / "command.json").read_text())
    private = tmp_path / metadata["private_original"]
    assert secret in private.read_text()
    assert json.loads((private.parent / "argv.json").read_text()) == command
    assert stat.S_IMODE(private.stat().st_mode) == 0o600


def test_parent_swap_during_creation_cannot_write_through_symlink(tmp_path, monkeypatch):
    from dbresilience import private_paths

    root = tmp_path / "project"
    root.mkdir()
    (root / ".local").mkdir(mode=0o700)
    outside = tmp_path / "outside"
    outside.mkdir()
    original_mkdir = os.mkdir

    def swapped(name, *args, **kwargs):
        if name == "phase2":
            (root / ".local").rename(root / "retained-local")
            (root / ".local").symlink_to(outside, target_is_directory=True)
        return original_mkdir(name, *args, **kwargs)

    monkeypatch.setattr(private_paths.os, "mkdir", swapped)
    with pytest.raises(ConfigurationError), private_directory(root, ".local", "phase2"):
        pytest.fail("A changed parent was accepted")
    assert not list(outside.iterdir())
    assert not list(root.rglob(".env"))
