import json

import numpy as np
import pytest

from scripts.workcell_joint_clearance import ROOT, rotate, signed_support, study


@pytest.mark.parametrize("sign", [-1, 1])
def test_signed_projection_includes_interior_and_both_ends(sign):
    v = np.array([2.,0.])
    angles = sign*np.array([-.1,.2,.6])
    normals = np.column_stack((np.cos(angles), np.sin(angles)))
    expected = [(rotate(v, t)-v)@n for t,n in zip(sign*np.array([0.,.2,.4]), normals, strict=True)]
    np.testing.assert_allclose(signed_support(v,normals,sign*.4),expected,atol=1e-12)


def test_shared_witness_and_quadrant_bound():
    saved = json.loads((ROOT/"workcell-joint-clearance-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-paired-caps-v1.json").read_bytes())
    assert saved["visual_sha256"] == prior["visual_sha256"]
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for a,b,c in zip(live["cases"][:3],live["cases"][3:],saved["cases"][:3],strict=True):
        assert a == dict(b,scene="source") == c
    for case in saved["cases"]:
        d = case["chord_um"]
        independent = next(v for c in prior["cases"] if c["scene"]==case["scene"] and c["reference"]=="550mm"
                           for v in c["checks"] if v["chord_um"]==d)
        assert case["upper"] == case["witnessed"] == {12.03:0,12.04:1,12.25:3}[d]
        for row in case["quadrants"]:
            assert np.linalg.norm(row["shift_um"]) == pytest.approx(d,abs=1e-8)
            assert all(p in row["possible"] for p in row["simultaneous"])
            assert all(p in independent["failures"] for p in row["possible"])
            assert row["minimum_um"] >= independent["minimum_um"]-1e-8 > 0
