from hashlib import sha256
from zipfile import ZipFile

import pytest

from scripts.paired_dowel_plate import build


def test_paired_plate_step_roundtrip(tmp_path):
    pytest.importorskip("build123d")
    target = tmp_path/"pair"
    report = build(target)
    fine, coarse = report["trials"]
    assert all(9 < v < 10 for v in fine["margins_um"])
    assert all(v < -40 for v in coarse["margins_um"])
    assert all(v < -9 for trial in (fine, coarse) for v in trial["negative_control_um"])
    with ZipFile(target/"dowel-pair.zip") as z:
        assert z.testzip() is None
        assert sha256(z.read("dowel-pair.step")).hexdigest() == report["step_sha256"]
        for trial in (fine, coarse):
            assert sha256(z.read(f"dowel-{trial['name']}.glb")).hexdigest() == trial["glb_sha256"]
    with pytest.raises(FileExistsError):
        build(target)
