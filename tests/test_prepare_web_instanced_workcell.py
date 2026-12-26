import pytest

from scripts import prepare_web_instanced_workcell as prepare


def test_export_is_exclusive_and_verified(tmp_path, monkeypatch):
    monkeypatch.setattr(prepare, "build", lambda: b"synthetic")
    path = tmp_path / "case.glb"
    receipt = prepare.export(path)
    assert path.read_bytes() == b"synthetic"
    assert receipt["sha256"] == prepare.digest(b"synthetic")
    assert receipt["submission_authorized"] is False
    with pytest.raises(FileExistsError):
        prepare.export(path)


def test_evidence_tampering_rejected(tmp_path):
    path = tmp_path / "report.json"
    path.write_text("{}")
    with pytest.raises(ValueError, match="digest"):
        prepare.pinned(path, "0"*64)
