import json

import numpy as np
import pytest

from scripts.workcell_seam_normal import ROOT, inward, study


def test_inward_normal_does_not_depend_on_winding():
    triangle = np.array([[0., 0., 0.], [1., 0., 1.], [0., 0., 1.]])
    normal = inward(triangle)
    np.testing.assert_allclose(normal, [-2**-.5, 2**-.5])
    np.testing.assert_allclose(normal, inward(triangle[[1, 0, 2]]))
    with pytest.raises(ValueError, match="Degenerate"):
        inward(triangle[[0, 0, 2]])


def test_normal_offsets_and_sampling():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-normal-v1.json").read_bytes())
    first, second = report["results"]
    assert first["base_x_normal_um"] > 1.99
    assert second["base_x_normal_um"] < 1.38
    for r in (first, second):
        assert np.linalg.norm(r["inward_xz"]) == pytest.approx(1)
        assert max(abs(d-2) for d in r["decoded_normal_um"]) < .03
        assert r["detections"]["ideal"] == r["detections"]["decoded"]
    assert sum(second["detections"]["decoded"]["square"]) == 32
    assert sum(second["detections"]["decoded"]["stratified"]) == 30


def test_normal_scan_keeps_geometry_and_unit_projected_steps():
    baseline = json.loads((ROOT / "workcell-seam-normal-v1.json").read_bytes())
    report = study(normal_scan=True)
    assert report == json.loads((ROOT / "workcell-seam-normal-scan-v1.json").read_bytes())
    for control, row in zip(baseline["results"], report["results"], strict=True):
        assert row["candidate_sha256"] == control["candidate_sha256"]
        positions = np.outer(report["projected_shifts_um"], row["scan_xz"])
        np.testing.assert_allclose(np.diff(positions @ control["inward_xz"]), np.ones(7))
        counts = [sum(r["detections"] for r in row["rows"] if r["layout"] == layout)
                  for layout in ("square", "horizontal", "vertical", "stratified")]
        assert counts == [32, 32, 32, 29]


@pytest.mark.parametrize("direction", [(0, 0), (1, 1), (0, 1, 0), (float("nan"), 1)])
def test_invalid_scan_vector(direction):
    from scripts.workcell_seam_roll import evaluate

    with pytest.raises(ValueError, match="unit XZ"):
        evaluate([], None, None, [], scan_xz=direction)
