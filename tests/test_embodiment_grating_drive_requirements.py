import math
import pytest
from projects.manipulator import embodiment_grating_drive_requirements as study


def test_signed_assist_intersection():
    assert study.assist_interval([4,-4],3.7) is None
    assert study.assist_interval([-4,-3],3) == [-6,-1]
    assert study.assist_interval([-3,3],3) == [0,0]
    with pytest.raises(ValueError):
        study.assist_interval([math.nan],3)


def test_part_mass_and_no_implicit_controller_uprating():
    r = study.audit()
    assert r["scalar_candidates"] == [] and r["qualified_installed_drive"] is None
    lo,hi = r["allowable_constant_assist_nm"]
    assert 0 < lo < hi
    demands = [h["shoulder_nm"] for h in r["holds"]]
    for h in r["holds"]:
        assert h["structural_and_stock_pass"] and h["remaining_peak_nm"] < 3.70
    assert max(abs(t-lo) for t in demands) == pytest.approx(3.70)
    assert max(abs(t-hi) for t in demands) == pytest.approx(3.70)
    for p in r["parts"].values():
        assert p["forearm_plus_drive_kg"] == pytest.approx(r["forearm_mass_kg"]+p["drive_mass_kg"])
        assert p["margins"]["nominal_output_nm"] > 0 > p["margins"]["registered_output_nm"]
        assert p["moving_torque_speed_qualified"] is None and p["thermal_hold_duration_s"] is None
    assert r["parts"]["cubemars_ak70_10_kv100"]["margins"]["mass_kg"] > 0
    assert r["parts"]["cubemars_ak10_9_v2_kv60"]["margins"]["mass_kg"] < 0
