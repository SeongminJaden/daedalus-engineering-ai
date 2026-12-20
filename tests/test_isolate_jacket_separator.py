import json

import pytest

from scripts.isolate_jacket_separator import DATA, isolate, study


def test_source_only_is_self_contained(tmp_path):
    path = tmp_path/"control.glb"
    report = study(path,source_only=True)
    archive = json.loads((DATA/"jacket-separator-001.json").read_bytes())
    assert "export" not in report
    assert json.loads(json.dumps(report["source"])) == archive["source"]
    assert path.read_bytes() == (DATA/"jacket-separator-001.glb").read_bytes()
    assert all(status=="clear_at_base" for width,status in report["source"]["decisions"])
    assert sum(report["source"]["triangles"].values()) == 24752
    assert sum(archive["export"]["triangles"].values()) == 8455


def test_changed_parent_and_existing_output(tmp_path):
    path = tmp_path/"existing.glb"
    path.write_bytes(b"preserve")
    with pytest.raises(ValueError,match="Changed workcell"):
        isolate(path,"0"*64)
    with pytest.raises(FileExistsError):
        study(path,source_only=True)
    assert path.read_bytes() == b"preserve"
