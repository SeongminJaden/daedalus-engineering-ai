import math

import pytest

from projects.manipulator import embodiment_annular_mix_limits as study


def pair():
    return (dict(duration_s=1, integral_nm2_s=[4, 0, 1, 0, 0, 0]),
            dict(duration_s=2, integral_nm2_s=[0, 8, 2, 0, 0, 0]))


def test_opposite_slopes_and_forward_boundary_parity():
    a,b = pair()
    limits = [1.5, 1.5, 1., 0, 0, 0]
    r = study.solve(a,b,limits)
    lo,hi = r["interval"]
    assert lo == pytest.approx(7/25) and hi == pytest.approx(9/23)
    assert r["axis_intervals"][2:] == [[0,1]]*4
    points = study.duty.envelope(a,b,lo,hi)["endpoints"]
    assert points[0]["rms_nm"][0] == pytest.approx(1.5)
    assert points[1]["rms_nm"][1] == pytest.approx(1.5)
    assert study.solve(a,b,[1.,1.,1.,0,0,0])["interval"] is None
    assert study.solve(a,a,[2.,0.,1.,0,0,0])["interval"] == [0,1]
    assert study.solve(a,b,[0,2.,1.,0,0,0])["interval"] == [1,1]
    assert study.solve(a,b,[2.,2.,0.,0,0,0])["axis_intervals"][2] is None


@pytest.mark.parametrize("limits", [[1]*5, [1]*5+[math.nan], [True]*6, [-1]*6])
def test_invalid_limits(limits):
    with pytest.raises(ValueError, match="six"):
        study.solve(*pair(), limits)


def test_missing_evidence_and_invalid_phases():
    limits = [2]*6
    result = study.assess({}, {"125.462_mm/endpoint":{"joint":"failed"}}, limits)
    assert result["125.462_mm/endpoint"]["status"] == "infeasible"
    assert result["145.462_mm/endpoint"]["status"] == "unknown"
    a,b = pair()
    with pytest.raises(ValueError, match="duration"):
        study.solve(a, dict(b,duration_s=0), limits)


def test_task_precision_is_mandatory_for_both_tasks():
    cases = study.report()["scenarios"]["arc_and_precise_arbor"]
    assert [key for key,row in cases.items() if row["eligible_interval"]] == ["145.462_mm/segmented"]
    assert cases["125.462_mm/segmented"]["duty"]["interval"] is not None
    assert cases["125.462_mm/segmented"]["paired_task_gate"] == "failed"
