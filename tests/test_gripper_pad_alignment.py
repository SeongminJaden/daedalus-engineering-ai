import numpy as np
import pytest

from scripts import gripper_pad_alignment as study


def test_opposed_shifts_defeat_one_rigid_placement():
    cases = study.report()["cases"]
    assert cases["source"]["nominal_pass"]
    assert not cases["single"]["nominal_pass"]
    assert cases["single"]["best_shift_mm"] == pytest.approx(1.5, abs=.00001)
    opposed = cases["opposed"]
    assert opposed["screens"] == cases["source"]["screens"]
    assert all(opposed["local_pass"])
    assert opposed["best_shift_mm"] is None
    assert opposed["lower_mm"] - opposed["upper_mm"] == pytest.approx(2.5, abs=.00001)


def test_placement_endpoints_match_direct_pad_containment():
    source = study.teeth.baseline.aperture.fixture()
    sides = study.teeth.jaw_sections(study.teeth.shifted(source, 3))
    result = study.fit(*sides)
    for shift, expected in ((1.249, False), (1.251, True), (1.749, True), (1.751, False)):
        ok = all(a <= y + shift + error - 2 and y + shift + error + 2 <= b
                 for side in sides for (a, b), y in zip(side, study.CENTERS, strict=True)
                 for error in (-.25, .25))
        assert ok == expected == (result["lower_mm"] <= shift <= result["upper_mm"])


def test_missing_or_unsorted_teeth():
    side = study.CENTERS[:, None] + np.array([-4, 4])
    assert study.fit(side[:-1], side)["status"] == "unresolved_correspondence"
    with pytest.raises(ValueError):
        study.fit(side[::-1], side)


def test_bundle_preserves_inputs_and_refuses_overwrite(tmp_path):
    import json
    from zipfile import ZipFile

    path = tmp_path / "controls.zip"
    manifest = study.export(path)
    with ZipFile(path) as archive:
        assert archive.read("manifest.json").decode() == manifest
        for name, row in json.loads(manifest)["cases"].items():
            data = archive.read(name + ".glb")
            assert study.teeth.baseline.aperture.digest(data) == row["sha256"]
            assert study.teeth.overlap(data) == row["overlap_mm"]
    with pytest.raises(FileExistsError):
        study.export(path)
