"""Synthetic filesystem failures; none of these fixtures represents a database experiment."""

import hashlib
import json
from unittest.mock import Mock

import pytest

from dbresilience import experiment_evidence as evidence
from dbresilience import experiments


@pytest.fixture
def record(monkeypatch, tmp_path):
    monkeypatch.setattr(evidence, "ROOT", tmp_path)
    (tmp_path / "compose.phase2.yaml").write_text("synthetic")
    monkeypatch.setattr(evidence, "run_command", lambda *a, **kw: Mock(stdout="baseline"))
    record = evidence.Record("WAL-01", tmp_path)
    record.event("synthetic_start")
    for name in ("before.json", "after.json", "wal-before.json", "wal-after.json"):
        record.save(name, {"synthetic": True})
    record.value["integrity_verification"] = {"ok": True}
    return record


def hashes(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}


def test_result_is_published_last_after_every_artifact_hash_is_verified(monkeypatch, record):
    published = []
    original = evidence.atomic_create

    def observed(path, data):
        if path.name == "result.json":
            assert (path.parent / "summary.md").exists()
            assert (path.parent / "sha256.json").exists()
        original(path, data)
        published.append(path.name)

    monkeypatch.setattr(evidence, "atomic_create", observed)
    record.finish("passed")
    assert published[-1] == "result.json"
    assert record.value["schema_version"] == 2
    expected = json.loads((record.folder / "sha256.json").read_text())
    assert expected == {
        name: value for name, value in hashes(record.folder).items() if name != "sha256.json"
    }
    assert not list(record.folder.glob("*.tmp"))


@pytest.mark.parametrize("failed_file", ["summary.md", "sha256.json", "result.json"])
def test_publication_failure_never_publishes_a_passed_result(monkeypatch, record, failed_file):
    before = hashes(record.folder)
    original = evidence.atomic_create

    def fail(path, data):
        if path.name == failed_file:
            raise OSError("Synthetic publication failure")
        return original(path, data)

    monkeypatch.setattr(evidence, "atomic_create", fail)
    with pytest.raises(evidence.PublicationError) as error:
        record.finish("passed")
    assert isinstance(error.value.__cause__, OSError)
    record.note_incomplete(None, error.value)
    assert not (record.folder / "result.json").exists()
    marker = json.loads((record.folder / "incomplete.json").read_text())
    assert marker["status"] == "inconclusive" and marker["execution_failure"] is None
    assert all(hashes(record.folder)[name] == digest for name, digest in before.items())


def test_hash_computation_failure_cannot_leave_a_final_success(monkeypatch, record):
    monkeypatch.setattr(
        evidence.hashlib, "sha256", Mock(side_effect=OSError("Synthetic hash failure"))
    )
    with pytest.raises(evidence.PublicationError):
        record.finish("passed")
    assert not (record.folder / "result.json").exists()


@pytest.mark.parametrize("existing", ["summary.md", "sha256.json", "result.json"])
def test_existing_final_artifact_is_never_replaced(record, existing):
    path = record.folder / existing
    path.write_text('{"historical":true}')
    before = hashes(record.folder)
    with pytest.raises(evidence.PublicationError):
        record.finish("passed")
    assert hashes(record.folder) == before


def test_repeated_finalization_preserves_completed_run_bytes(record):
    record.finish("passed")
    before = hashes(record.folder)
    with pytest.raises(evidence.PublicationError, match="already attempted"):
        record.finish("failed")
    assert hashes(record.folder) == before


def test_partial_artifact_is_detected_before_finalization(record):
    (record.folder / "after.json").write_text('{"incomplete":')
    with pytest.raises(evidence.PublicationError):
        record.finish("passed")
    assert not (record.folder / "result.json").exists()


def test_partial_atomic_write_never_exposes_destination(monkeypatch, tmp_path):
    original = evidence.os.fsync
    monkeypatch.setattr(evidence.os, "fsync", Mock(side_effect=OSError("Synthetic partial write")))
    with pytest.raises(OSError):
        evidence.atomic_create(tmp_path / "artifact.json", b'{"prepared":true}')
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(evidence.os, "fsync", original)


def test_failure_before_result_preparation_leaves_no_success(monkeypatch, record):
    original = evidence.json_text

    def fail(value):
        if value.get("status") == "passed":
            raise TypeError("Synthetic serialization failure")
        return original(value)

    monkeypatch.setattr(evidence, "json_text", fail)
    with pytest.raises(evidence.PublicationError):
        record.finish("passed")
    assert not (record.folder / "result.json").exists()


def test_missing_required_artifact_and_inconsistent_events_are_rejected(record):
    (record.folder / "events.jsonl").write_text("{}\n")
    with pytest.raises(evidence.PublicationError):
        record.finish("passed")
    assert not (record.folder / "result.json").exists()


def test_original_execution_exception_survives_publication_failure(monkeypatch, tmp_path):
    original = ValueError("Synthetic original execution failure")
    record = Mock(value={})
    record.finish.side_effect = evidence.PublicationError("Synthetic evidence failure")
    monkeypatch.setattr(experiments, "verify_target", lambda c: {})
    monkeypatch.setattr(experiments, "Record", lambda *a: record)
    monkeypatch.setattr(experiments, "snapshot", Mock(side_effect=original))
    with pytest.raises(ValueError) as error:
        experiments.run_scenario(None, "WAL-01", tmp_path)
    assert error.value is original
    record.finish.assert_called_once_with("failed")
    record.note_incomplete.assert_called_once()


def test_failure_marker_error_is_only_a_note_and_never_masks_the_cause(monkeypatch, record):
    original = ValueError("Synthetic original failure")
    monkeypatch.setattr(record, "save", Mock(side_effect=OSError("Synthetic full storage")))
    record.note_incomplete(original, evidence.PublicationError("Synthetic publication failure"))
    assert any("marker unavailable" in note for note in original.__notes__)


def test_published_result_cleanup_error_preserves_complete_artifacts(monkeypatch, record):
    original = evidence.Path.unlink

    def fail_final_temporary_cleanup(path, *args, **kwargs):
        if path.name.startswith(".result.json."):
            raise OSError("Synthetic temporary cleanup failure after publication")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(evidence.Path, "unlink", fail_final_temporary_cleanup)
    with pytest.raises(evidence.PublicationError, match="Final result is published") as error:
        record.finish("passed")
    result = record.folder / "result.json"
    before = result.read_bytes()
    expected = json.loads((record.folder / "sha256.json").read_text())
    assert all(
        hashlib.sha256((record.folder / name).read_bytes()).hexdigest() == digest
        for name, digest in expected.items()
    )
    record.note_incomplete(None, error.value)
    assert result.read_bytes() == before
    assert not (record.folder / "incomplete.json").exists()


def test_mocked_cli_prints_success_only_after_run_completion(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(experiments.Config, "load", lambda p: object())
    monkeypatch.setattr(experiments, "run_scenario", Mock(return_value=tmp_path))
    monkeypatch.setattr("sys.argv", ["experiments", "WAL-01"])
    assert experiments.main() == tmp_path
    assert json.loads(capsys.readouterr().out)["status"] == "passed"


def test_mocked_cli_never_prints_success_after_publication_failure(monkeypatch, capsys):
    monkeypatch.setattr(experiments.Config, "load", lambda p: object())
    monkeypatch.setattr(
        experiments,
        "run_scenario",
        Mock(side_effect=evidence.PublicationError("Synthetic publication failure")),
    )
    monkeypatch.setattr("sys.argv", ["experiments", "WAL-01"])
    with pytest.raises(evidence.PublicationError):
        experiments.main()
    assert not capsys.readouterr().out
