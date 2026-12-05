"""Phase 1 preservation against mocked immutable Git objects; no infrastructure access."""

import importlib.util
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from dbresilience.config import ConfigurationError


@pytest.fixture
def verifier(monkeypatch):
    denied = Mock(side_effect=AssertionError("Import must not inspect external resources"))
    monkeypatch.setattr(subprocess, "check_output", denied)
    path = Path(__file__).resolve().parents[2] / "scripts/verify_phase2_preservation.py"
    spec = importlib.util.spec_from_file_location("preservation_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    denied.assert_not_called()
    return module


@pytest.fixture
def baseline(verifier, monkeypatch, tmp_path):
    blobs = {
        **{name: b"approved Phase 1 core\n" for name in verifier.PHASE1_CORE},
        "sql/001_schema.sql": b"approved schema\n",
        "tests/integration/test_transactions.py": b"approved financial regression\n",
        "docs/evidence/original.txt": b"original Phase 1 capture\n",
        "docs/evidence/sanitized/README.md": b"approved provenance\n",
        "README.md": b"approved documentation\n",
    }
    for name, content in blobs.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def git(command, **kwargs):
        assert command[:2] == ["git", "--no-optional-locks"]
        assert kwargs == {"cwd": tmp_path, "stderr": subprocess.PIPE}
        assert "HEAD" not in " ".join(command)
        assert verifier.PHASE1_BASELINE == "a390c8da9a31dd3f1871b637493d6f59d1545195"
        if command[2:] == ["ls-tree", "-r", "-z", "--name-only", verifier.PHASE1_BASELINE]:
            return "\0".join(sorted(blobs)).encode() + b"\0"
        assert command[2:4] == ["cat-file", "blob"]
        sha, name = command[4].split(":", 1)
        assert sha == verifier.PHASE1_BASELINE
        return blobs[name]

    reader = Mock(side_effect=git)
    monkeypatch.setattr(verifier.subprocess, "check_output", reader)
    return tmp_path, blobs, reader


def test_only_original_phase1_selection_is_compared(verifier, baseline):
    root, _, reader = baseline
    extra = root / "docs/evidence/phase2/new-capture.json"
    extra.parent.mkdir(parents=True)
    extra.write_text('{"phase":2}\n')
    (root / "docs/evidence/sanitized/README.md").write_text("intentional provenance update\n")
    (root / "README.md").write_text("current project documentation\n")
    assert verifier.verify_phase1_files(root) == 8
    queried = [call.args[0][-1] for call in reader.call_args_list[1:]]
    assert len(queried) == 8
    assert all("phase2/" not in name and not name.endswith("README.md") for name in queried)


def test_committed_regression_is_detected_even_when_head_would_match(verifier, baseline):
    root, _, reader = baseline
    path = root / "src/dbresilience/transfers.py"
    # These bytes model an already committed regression; the mocked HEAD is never consulted.
    path.write_bytes(b"regressed implementation matching current HEAD\n")
    with pytest.raises(ConfigurationError, match="changed from a390c8.*transfers.py"):
        verifier.verify_phase1_files(root)
    assert all("HEAD" not in " ".join(call.args[0]) for call in reader.call_args_list)


@pytest.mark.parametrize("replacement", ["missing", "directory", "symlink"])
def test_missing_or_replaced_original_files_are_rejected(verifier, baseline, replacement):
    root, _, _ = baseline
    path = root / "sql/001_schema.sql"
    original = path.read_bytes()
    path.unlink()
    if replacement == "directory":
        path.mkdir()
    elif replacement == "symlink":
        target = root / "same-bytes.sql"
        target.write_bytes(original)
        path.symlink_to(target)
    with pytest.raises(ConfigurationError, match="missing, non-regular or symlinked: sql/"):
        verifier.verify_phase1_files(root)


@pytest.mark.parametrize(
    "tree",
    [b"", b"unterminated", b"../outside\0", b"/outside\0", b"a\0a\0", b"\xff\0", b"sql/./x\0"],
)
def test_malformed_baseline_tree_fails_closed(verifier, monkeypatch, tmp_path, tree):
    reader = Mock(return_value=tree)
    monkeypatch.setattr(verifier.subprocess, "check_output", reader)
    with pytest.raises(ConfigurationError, match="baseline tree"):
        verifier.verify_phase1_files(tmp_path)
    assert reader.call_count == 1


def test_incomplete_baseline_tree_cannot_silently_reduce_protection(
    verifier, monkeypatch, tmp_path
):
    reader = Mock(return_value=b"docs/evidence/original.txt\0")
    monkeypatch.setattr(verifier.subprocess, "check_output", reader)
    with pytest.raises(ConfigurationError, match="missing protected core files"):
        verifier.verify_phase1_files(tmp_path)
    assert reader.call_count == 1


@pytest.mark.parametrize("error", [OSError(), subprocess.CalledProcessError(128, ["git"])])
def test_unavailable_baseline_never_falls_back_to_head(verifier, monkeypatch, tmp_path, error):
    reader = Mock(side_effect=error)
    monkeypatch.setattr(verifier.subprocess, "check_output", reader)
    with pytest.raises(ConfigurationError, match="Cannot read the approved Phase 1 Git baseline"):
        verifier.verify_phase1_files(tmp_path)
    assert reader.call_count == 1


def test_unavailable_original_blob_is_fatal(verifier, baseline):
    root, _, reader = baseline
    original = reader.side_effect

    def missing_blob(command, **kwargs):
        if "cat-file" in command:
            raise subprocess.CalledProcessError(128, command)
        return original(command, **kwargs)

    reader.side_effect = missing_blob
    with pytest.raises(ConfigurationError, match="Cannot read the approved Phase 1 Git baseline"):
        verifier.verify_phase1_files(root)
    assert reader.call_count == 2


def test_preservation_failure_precedes_configuration_docker_and_sql(verifier, monkeypatch):
    error = ConfigurationError("Synthetic committed regression")
    monkeypatch.setattr(verifier, "verify_phase1_files", Mock(side_effect=error))
    spies = []
    for module, name in (
        (verifier.Config, "load"),
        (verifier, "assert_container"),
        (verifier, "verify_target"),
        (verifier, "connect"),
    ):
        spy = Mock(side_effect=AssertionError("Failed source check accessed infrastructure"))
        monkeypatch.setattr(module, name, spy)
        spies.append(spy)
    with pytest.raises(ConfigurationError) as caught:
        verifier.main()
    assert caught.value is error
    assert all(spy.call_count == 0 for spy in spies)
