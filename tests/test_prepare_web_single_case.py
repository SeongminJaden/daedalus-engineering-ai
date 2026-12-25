import json
import pytest

from scripts.prepare_web_single_case import FILE, MANIFEST, manifest, verify, write


def test_single_glb_and_tamper_detection(tmp_path):
    path = tmp_path / "case"
    record = write(path)
    assert sorted(p.name for p in path.iterdir()) == [MANIFEST,FILE]
    assert not record["submission_authorized"] and record["quote_credits"] is None
    assert verify(path) == record
    with pytest.raises(FileExistsError):
        write(path)
    (path / FILE).write_bytes(b"changed")
    with pytest.raises(ValueError,match="Source"):
        verify(path)


def test_duplicate_source_cannot_be_prepared():
    from scripts.prepare_web_occlusion_workcell import digest
    blob = b"test"
    with pytest.raises(ValueError,match="archived"):
        manifest(blob,dict(source_sha256=digest(blob),source_matches=[402]))


def test_reserialized_archived_scene_cannot_be_prepared():
    from scripts.prepare_web_occlusion_workcell import digest

    blob = b"synthetic"
    plan = dict(source_sha256=digest(blob), source_matches=[],
                archived_scene_check=dict(matching_jobs=[402]))
    with pytest.raises(ValueError, match="archived"):
        manifest(blob, plan)
