import json

import pytest

from scripts import prepare_web_motion_single_case as motion


def test_single_motion_packet_and_tamper(tmp_path):
    directory = tmp_path / "motion"
    data = motion.write(directory)
    assert sorted(p.name for p in directory.iterdir()) == [motion.MANIFEST, motion.FILE]
    assert data == motion.verify(directory)
    assert not data["submission_authorized"] and data["quote_credits"] is None
    assert data["source_track_samples"]["0.25"] != data["source_track_samples"]["0.75"]
    with pytest.raises(FileExistsError):
        motion.write(directory)
    (directory / motion.FILE).write_bytes(b"bad")
    with pytest.raises(ValueError, match="pinned"):
        motion.verify(directory)


def test_rejects_archived_equivalent(monkeypatch):
    monkeypatch.setattr(motion, "archived_scene_matches",
                        lambda blob, sources: dict(checked_jobs=[402], matching_jobs=[402]))
    with pytest.raises(ValueError, match="Previously submitted"):
        motion.record()


def test_rejects_manifest_edit(tmp_path):
    directory = tmp_path / "motion"
    motion.write(directory)
    path = directory / motion.MANIFEST
    data = json.loads(path.read_text())
    data["submission_authorized"] = True
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="pinned"):
        motion.verify(directory)
