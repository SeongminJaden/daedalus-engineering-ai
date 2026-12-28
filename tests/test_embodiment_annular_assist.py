import pytest

from projects.manipulator import embodiment_annular_assist as study


def test_signed_interval_and_gain_uncertainty_reflect_exactly():
    positive=study.interval([3,3],1,.5,.1)
    negative=study.interval([-3,-3],1,.5,.1)
    assert positive["delivered_interval_nm"]==[2.5,3.5]
    assert positive["nominal_interval_nm"]==pytest.approx([2.5/.9,3.5/1.1])
    assert negative["nominal_interval_nm"]==pytest.approx([-3.5/1.1,-2.5/.9])
    assert study.intersect([positive["nominal_interval_nm"],negative["nominal_interval_nm"]]) is None


def test_infeasible_constraints_and_intervalwise_uncertainty():
    assert study.interval([-2,2],1,4,0)["nominal_interval_nm"] is None
    assert study.interval([-2,2],3,1,0)["nominal_interval_nm"] is None
    assert study.interval([3,3],.1,4,.1)["nominal_interval_nm"] is None
    # Variable delivery can pick a different adverse endpoint on each tick.
    assert study.witness([0,2],1,1,2,.1)["worst_rms_nm"]==pytest.approx(1.1)
    with pytest.raises(ValueError):
        study.interval([0],1,1,1)


def test_common_setting_passes_and_smaller_grid_setting_fails_long_arm():
    d=study.report()
    selected=d["minimum_magnitude_centinewton_meter_setting_nm"]
    assert selected-.01 < d["shared_nominal_interval_nm"][0] <= selected
    assert all(not a["baseline"]["passes"] and a["selected_setting_witness"]["passes"] for a in d["arms"].values())
    assert d["arms"]["145.462_mm"]["selected_setting_witness"]["rms_margin_nm"] < .0001
