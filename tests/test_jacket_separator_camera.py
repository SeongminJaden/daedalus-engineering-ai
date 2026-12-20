import json

import pytest

from scripts.jacket_separator_camera import DATA, NX, NZ, compare, np, pixels, study


def test_local_subset_has_identical_masks():
    d = study(DATA/"jacket-separator-001.glb",8)
    assert d["comparison"] == "local"
    assert len(d["rows"]) == 4
    for row in d["rows"]:
        assert len(row["phases"]) == 16
        assert all(p["lost"] == p["gained"] == 0 for p in row["phases"])


def test_pixel_ties_and_disconnected_gaps():
    mask = np.zeros(((NX+1)*4,(NZ+1)*4),bool)
    mask[:,10:20] = True
    assert next(pixels(mask,4))[0].sum() == 3
    mask[:,80:110] = True
    with pytest.raises(ValueError,match="disconnected"):
        compare(mask,mask,4)


def test_camera_archive():
    d = json.loads((DATA/"jacket-separator-camera-v1.json").read_bytes())
    assert d["comparison"] == "WEB 400" and d["subsamples_per_axis"] == 16
    phases = [p for row in d["rows"] for p in row["phases"]]
    assert len(phases) == 64
    assert min(p["lost"] for p in phases) == 33
    assert sum(p["candidate_min_px"] < p["source_min_px"] for p in phases) == 60
