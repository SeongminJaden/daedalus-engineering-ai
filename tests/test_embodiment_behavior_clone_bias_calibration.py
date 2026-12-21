import json
import math
import pytest

from projects.manipulator import embodiment_behavior_clone_bias_calibration as m


def test_degeneracy_and_conditioning():
    for s1 in (2.,2.+1e-11):
        assert m.fit(2.,s1,1.,1.)["status"]=="unobservable"
    assert m.fit(1,2,2,1)["status"]=="inconsistent_negative_mass"
    with pytest.raises(ValueError,match="Nonfinite"):
        m.fit(1,2,math.nan,1)
    s0,s1=2.,1.5
    mass,bias=.3,.05
    noise=.001
    r=m.fit(s0,s1,s0*mass+bias+noise,s1*mass+bias-noise)
    assert abs(r["mass_kg"]-mass)==pytest.approx(r["mass_error_gain_kg_per_nm"]*noise)
    assert abs(r["bias_nm"]-bias)==pytest.approx(r["bias_error_gain_nm_per_nm"]*noise)
    assert m.choose_second(2.,{"b":3.,"a":1.})=="a"


def test_frozen_out_of_fit_validation():
    result=m.study()
    assert result==json.loads((m.prior.fb.bc.ROOT/"embodiment-behavior-clone-bias-calibration-v1.json").read_text())
    assert abs(result["two_hold"]["mass_error_kg"])<1e-12 and abs(result["two_hold"]["bias_error_nm"])<1e-12
    assert result["one_hold_zero_bias"]["mass_error_kg"]>.025
    assert result["second_pose"]==max(result["candidate_pairs"],key=lambda r:abs(r["sensitivity_difference_nm_per_kg"]))["second_pose_sha256"]
    validation=result["validation"]
    assert len(validation)==12 and not {r["pose_sha256"] for r in validation} & {result["first_pose"],result["second_pose"]}
    assert max(abs(x) for r in validation for x in r["models"]["two_hold"]["physical_torque_errors_nm"])<1e-13
