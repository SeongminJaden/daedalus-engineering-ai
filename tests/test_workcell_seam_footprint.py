import json

import numpy as np

from scripts.workcell_seam_footprint import ROOT, coordinates, study


def test_subrays_preserve_each_pixel_center_and_budget():
    normal = np.array([.6, .8])
    centers = coordinates(normal, 1)
    for n in (4, 8):
        grid = coordinates(normal, n)
        assert grid.shape == (128, 32, n*n, 2)
        np.testing.assert_allclose(grid.mean(axis=2), centers[:, :, 0], atol=1e-18)


def test_integrated_coverage_against_point_controls():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-footprint-v1.json").read_bytes())
    prior = json.loads((ROOT / "workcell-seam-width-v1.json").read_bytes())
    controls = {(r["face"], r["width_um"]): r for r in prior["results"]}
    for row in report["results"]:
        width = row["width_um"]
        result = row["detections"]
        point = controls[row["face"], width]["layouts"]
        assert result["1"] == {k: v["detections"] for k, v in point.items()}
        if width == 0:
            assert all(sum(c.values()) == 0 for c in result.values())
        if width == 1.5:
            assert min(result["4"].values()) > 0 and max(result["8"].values()) == 0
        if width >= 2:
            assert min(result["8"].values()) == 32
