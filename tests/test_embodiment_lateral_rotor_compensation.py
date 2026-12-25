import numpy as np
import pytest

from projects.manipulator import embodiment_lateral_rotor_compensation as study


def test_signed_correction_and_zero_control():
    original = np.arange(6,dtype=float)
    acceleration = np.arange(-3.,3.)
    for inertia in (0., .25):
        corrected = study.compensate(original,acceleration,1,inertia)
        np.testing.assert_array_equal(corrected-original,[0.,-2*inertia,0.,0.,0.,0.])
    with pytest.raises(ValueError):
        study.compensate(original,acceleration,1,-.1)


def test_model_inverse_consistency():
    arm = study.prior.source.radial.bc.build_arm()
    q,v,a = (np.linspace(lo,hi,6) for lo,hi in ((-.1,.2),(.02,-.01),(-.6,.5)))
    joint, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    inertia = study.prior.sizing.references()[study.PART]["ideal_output_rotor_inertia_kg_m2"]
    torque = study.compensate(study.loaded.payload.torque(arm,q,v,a,.125),a,joint,inertia)
    np.testing.assert_allclose(study.prior.plant(joint,inertia)(arm,q,v,torque,2700.),a,atol=1e-10)


def test_replay_lineage_and_gates():
    report = study.audit()
    parent = study.prior.source.radial.previous.pinned(study.prior.source.ARCHIVE.with_name(study.SOURCE),study.SHA)
    original = parent["runs"][study.PART]["trace"]
    run = report["compensated"]
    assert report["controls"]["uncompensated"]["passed"] is False and report["controls"]["zero"]["passed"] is True
    for key in ("q_rad","qd_rad_s","reference_q_rad"):
        assert run["trace"][0][key] == original[0][key]
    assert [r["reference_q_rad"] for r in run["trace"]] == [r["reference_q_rad"] for r in original]
    assert run["clipped_commands"] == sum(bool(r["command"]["clipped_joints"]) for r in run["trace"] if r["command"])
    assert run["terminal_error_m"] == run["trace"][-1]["error_m"] < report["limits"]["goal_limit_m"]
    assert run["passed"] and all(run["checks"].values())
    assert len(run["beam"]) == 32 and max(abs(s["projection_error_nm"]) for s in run["beam"]) < 1e-8
    assert report["evaluation_use"] == "reused_development" and report["independent_evaluation"] is None
