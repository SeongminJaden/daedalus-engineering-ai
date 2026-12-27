import copy
import pytest

from projects.manipulator import embodiment_frame_carton_retime as study


def test_pinned_control_and_revised_deadline():
    baseline=study.io.pinned(study.SOURCE)
    result=study.score(baseline["run"],baseline,24)
    assert not result["passed"] and result["checks"]==baseline["checks"]
    assert result["error_at_24_ticks_m"]==result["final_error_m"]
    changed=copy.deepcopy(baseline["run"])
    changed["ticks"]=32
    with pytest.raises(ValueError,match="deadline"):
        study.score(changed,baseline,32)
    changed["trace"][0]["qd_rad_s"][0]+=.001
    changed["trace_sha256"]=study.io.digest(changed["trace"])
    with pytest.raises(ValueError,match="initial state"):
        study.score(changed,baseline,32)


def test_one_slower_trial_has_same_command_and_actual_state(monkeypatch):
    base=study.io.pinned(study.SOURCE)
    class Verified(Exception):
        pass
    def inspect(arm,stock,start,target,goal,ticks,inertia,prep):
        assert ticks==32 and start==base["start"] and goal==base["goal_m"]
        assert target==base["run"]["trace"][-1]["reference_q_rad"]
        assert inertia==base["design"]["inertia_kg_m2"] and prep["limits"]==base["limits"]
        raise Verified
    monkeypatch.setattr(study.prior.seq.selection.timing,"movement",inspect)
    with pytest.raises(Verified):
        study.report()
