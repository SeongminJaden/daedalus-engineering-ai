import copy
import pytest
from projects.manipulator import embodiment_frame_carton_settle as study


def test_actual_terminal_state_required():
    move,base=map(study.io.pinned,(study.SOURCE,study.timing.SOURCE))
    state=study.handoff(move,base)
    assert state["qd_rad_s"]==move["run"]["trace"][-1]["qd_rad_s"]
    assert any(abs(v)>0 for v in state["qd_rad_s"])
    altered=copy.deepcopy(move)
    altered["run"]["trace"][-1]["qd_rad_s"]=[0.]*6
    with pytest.raises(ValueError,match="trace"):
        study.handoff(altered,base)


def test_unchanged_reference_and_nonreset_plant_call(monkeypatch):
    move,base=map(study.io.pinned,(study.SOURCE,study.timing.SOURCE))
    end=study.handoff(move,base)
    class Checked(Exception):
        pass
    def inspect(arm,stock,state,target,goal,ticks,inertia,prep):
        assert state==end and target==end["reference_q_rad"]
        assert goal==base["goal_m"] and ticks==8 and prep["limits"]==base["limits"]
        raise Checked
    monkeypatch.setattr(study.timing.prior.seq.selection.timing,"movement",inspect)
    with pytest.raises(Checked):
        study.report()
