import pytest
from projects.manipulator import embodiment_ak70_payload_envelope as study


def test_both_signed_faces_and_constant_infeasibility():
    rows = [dict(zero_nm=3.,slope_nm_per_kg=-2.),dict(zero_nm=-2.,slope_nm_per_kg=5.)]
    result = study.interval(rows,2.)
    assert (result["min_kg"],result["max_kg"]) == (.5,.8)
    assert not study.interval(rows+[dict(zero_nm=3.,slope_nm_per_kg=0.)],2.)["feasible"]
    with pytest.raises(ValueError):
        study.interval([],2.)


def test_exact_limiting_equation_and_load_controls():
    result = study.report()
    for cap, interval in zip(result["cap_order_nm"],result["joint_intervals"]):
        row, upper = interval["upper_witness"],interval["max_kg"]
        assert abs(row["zero_nm"]+upper*row["slope_nm_per_kg"]) == pytest.approx(cap)
        assert abs(row["zero_nm"]+(upper+.000001)*row["slope_nm_per_kg"]) > cap
    assert result["direct_110g_max_residual_nm"] < 1e-12
    assert result["peak_nm_by_load_kg"]["0.1"] == pytest.approx(3.698837345316587)
