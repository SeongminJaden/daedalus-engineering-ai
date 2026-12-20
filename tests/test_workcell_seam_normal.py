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
