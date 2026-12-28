import zipfile

import pytest

from scripts.check_stage_draco import ROOT, audit, report


def test_stage_source_and_wrong_delivery(tmp_path):
    with zipfile.ZipFile(ROOT / "inspection-stage-001.zip") as archive:
        source = archive.read("inspection-stage.glb")
    rows = audit(source)
    assert sum(r["triangles"] for r in rows) == 242
    assert not any(r["beyond_declared"] for r in rows)
    path = tmp_path / "wrong.glb"
    path.write_bytes(source)
    with pytest.raises(ValueError, match="Wrong WEB 348"):
        report(path)
