import pytest
from projects.manipulator import embodiment_frame_label_roll_loaded_retime as study


def test_loaded_baseline_failures_and_interior_reference_tamper():
    control=study.io.pinned(study.SOURCE)
    run=control["run"]
    state={k:run["trace"][0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    score=study.assess(run,control,state,48)
    assert {k for k,v in score["checks"].items() if not v}=={"stress_budget","torque_budget"}
    assert score["final_error_m"]==score["error_at_48_ticks_m"]
    run["trace"][12]["reference_q_rad"][0]+=.001
    run["trace_sha256"]=study.io.digest(run["trace"])
    with pytest.raises(ValueError,match="reference"):
        study.assess(run,control,state,48)


def test_150g_fixed_plant_and_exact_conditional_release(monkeypatch):
    p=study.io.pinned(study.SOURCE)["plan"]
    class Checked(Exception):
        pass
    def inspect(arm,controller,stock,state,target,goal,ticks,inertia,prep,*,mass):
        assert arm is controller and ticks==64 and mass==.15
        assert p["start_sha256"]==study.io.digest(state)
        assert target==p["fixed_joint_target"] and goal==p["goal_m"] and prep["limits"]==p["limits"]
        raise Checked
    monkeypatch.setattr(study.prior.mass_plant,"movement",inspect)
    with pytest.raises(Checked):
        study.report()
