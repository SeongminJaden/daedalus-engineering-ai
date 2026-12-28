import math
import pytest

from projects.manipulator import embodiment_annular_mix_margin as study


def phase(t, squared):
    return dict(duration_s=t, integral_nm2_s=[t*r for r in squared])


def test_crossing_and_count_conversion_verified_by_forward_rms():
    a = phase(2,[4,0,0,0,0,0])
    b = phase(4,[0,4,0,0,0,0])
    limits = [1]*6
    m = study.minimum(a,b,limits)
    assert m["minimum_multiplier"] == pytest.approx(math.sqrt(2))
    assert m["optimal_index_count_fraction"] == pytest.approx([1/3,1/3])
    assert m["limiting_axes_at_lowest_fraction"] == [1,2]
    for f in (.3,1/3,.4):
        v = study.inverse.duty.envelope(a,b,f,f)["midpoint"]["rms_nm"]
        if f == 1/3:
            assert max(v) == pytest.approx(m["minimum_multiplier"])
        else:
            assert max(v) > m["minimum_multiplier"]


def test_flat_optimum_and_zero_cap_cases():
    a = phase(1,[4,0,3,0,0,0])
    b = phase(1,[0,4,3,0,0,0])
    assert study.minimum(a,b,[1]*6)["optimal_index_count_fraction"] == [.25,.75]
    assert study.minimum(a,b,[0,1,1,1,1,1])["optimal_index_count_fraction"] == [1,1]
    assert study.minimum(a,b,[0,0,1,1,1,1]) is None
    with pytest.raises(ValueError):
        study.minimum(a,b,[math.nan]*6)


def test_precision_failure_suppresses_duty_only_result():
    rows = study.report()["scenarios"]["arc_and_precise_arbor"]
    assert [k for k,v in rows.items() if v["eligible_multiplier"] is not None] == ["145.462_mm/segmented"]
    assert rows["125.462_mm/segmented"]["duty_only"]["minimum_multiplier"] < 1
