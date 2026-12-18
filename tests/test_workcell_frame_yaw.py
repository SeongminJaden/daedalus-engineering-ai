import json

import numpy as np
import pytest

from scripts.workcell_frame_yaw import ORIGIN, ROOT, rotate, study


def test_rotation_sign_and_inverse():
    points = np.array([ORIGIN, ORIGIN + [1., 0.]])
    result = rotate(points, np.pi/2)
    np.testing.assert_allclose(result, [ORIGIN, ORIGIN+[0., 1.]])
    np.testing.assert_allclose(rotate(result, -np.pi/2), points)


def test_source_control():
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    result = study(source, candidate=True)
    assert not result["matches_web_400"]
    assert min(result["initial_gaps_um"]) > 0
    for c in result["cases"]:
        assert not c["gained"] and c["clear"] == 40-len(c["lost"])


def test_yaw_displacement_and_losses():
    old = json.loads((ROOT/"workcell-global-bias-v1.json").read_bytes())
    d = json.loads((ROOT/"workcell-frame-yaw-v1.json").read_bytes())
    for k in ("source_sha256","visual_sha256","collision_sha256","diameter_mm"):
        assert d[k] == old[k]
    gaps = np.concatenate([t["exact_center_gaps_um"] for t in old["trays"]])
    np.testing.assert_allclose(d["initial_gaps_um"], gaps, atol=1e-8)
    for c in d["cases"]:
        assert np.linalg.norm(c["center_shifts_um"], axis=1).max() == pytest.approx(c["center_limit_um"])
        assert c["maximum_command_shift_um"] > c["center_limit_um"]
        assert all(gaps[j]>0 for j in c["lost"])
        assert all(gaps[j]<=0 for j in c["gained"])
        assert c["clear"] == (gaps>0).sum()-len(c["lost"])+len(c["gained"])
    assert [c["clear"] for c in d["cases"]] == [31,33,30,30,27,24,21,15]
