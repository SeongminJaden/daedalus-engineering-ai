import pytest
from projects.manipulator import embodiment_frame_label_roll_retime as study


def test_baseline_parity_and_carry_velocity_guard():
    source=study.io.pinned(study.SOURCE)
    own=source["run"]["trace"][0]
    state={k:own[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    score=study.assess(source["run"],source,state,32)
    assert score["checks"]==source["checks"] and not score["passed"]
    assert score["original_deadline_error_m"]==score["terminal_error_m"]
    state["qd_rad_s"]=[v+.001 for v in state["qd_rad_s"]]
    with pytest.raises(ValueError,match="state"):
        study.assess(source["run"],source,state,32)


def test_only_new_registered_candidate_next_to_plant(monkeypatch):
    base=study.io.pinned(study.SOURCE)["plan"]
    class Captured(Exception):
        pass
    def inspect(arm,measure,state,target,goal,ticks,inertia,prep):
        assert study.io.digest(state)==base["start_sha256"]
        assert ticks==48 and goal==base["goal_m"] and target==base["fixed_action_and_joint_target"][1]
        assert prep["limits"]==base["limits"] and inertia==base["design"]["inertia_kg_m2"]
        raise Captured
    monkeypatch.setattr(study.seq.selection.timing,"movement",inspect)
    with pytest.raises(Captured):
        study.report()
