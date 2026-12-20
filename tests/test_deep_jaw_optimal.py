import json

import pytest

from scripts.deep_jaw_optimal import clearance, optimize, study


def test_symmetric_upper_bound_and_plateau():
    report = study()
    assert report == json.loads((clearance.compare.ROOT/"workcell-deep-jaw-optimal-v1.json").read_bytes())
    for row in report["results"]:
        tied,near,mid,fast,wall = row["cases"]
        assert tied["status"] == "blocked"
        assert near["verified"]["minimum_gap_nm"] == pytest.approx(
            2*row["archived_gap_at_101_percent_nm"],rel=1e-6)
        assert [c["limiter"] for c in (near,mid,fast,wall)] == ["slope"]*3+["wall"]
        for case,expected in zip((near,mid,fast,wall),(1.5,15,75,100),strict=True):
            assert case["verified"]["minimum_gap_nm"] == pytest.approx(expected*row["width_um"],rel=2e-5)


def test_shifted_ramp_loses_clearance_and_asymmetric_gates_rejected():
    boxes = [[0.,.5e-6,-.0007,-.0003],[.5e-6,1e-6,.0003,.0007]]
    best = optimize(boxes,.3e-6,.0004,1.1)
    shifted = [[z,x+5e-9] for z,x in best["path_zx_m"]]
    result = clearance.budget(shifted,boxes,1e-6,.3e-6,.0004)
    assert result["minimum_gap_nm"] == pytest.approx(10.,rel=1e-5)
    assert optimize(boxes,.3e-6,.0008,2.)["status"] == "blocked"
    boxes[0][1] = .4e-6
    with pytest.raises(ValueError):
        optimize(boxes,.3e-6,.0004,1.1)
