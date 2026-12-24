import pytest
import numpy as np
from projects.manipulator import embodiment_design_support_duration as audit


def test_original_period_identical_applied_torque_and_states():
    arm = audit.parent.source.panel.prior.build_arm()
    seed = [0.,-.5,1.,0.,-.5,0.]
    end = [0.,-.45,.95,0.,-.45,0.]
    goal = [.50,.15,0.]
    endpoint = dict(ik=dict(q_rad=end),mechanics=dict(q_sha256=audit.parent.source.digest(end)))
    original = audit.parent.beam.tracking.replay(arm,audit.parent.reference(seed,endpoint),goal,4.)
    reproduced = audit.replay(arm,seed,end,goal,8)
    assert original["terminal_task_error_m"] == reproduced["terminal_task_error_m"]
    for a,b in zip(original["trace"],reproduced["trace"],strict=True):
        assert a["q_rad"]==b["q_rad"] and a["qd_rad_s"]==b["qd_rad_s"] and a["command"]==b["command"]


def test_half_second_doubles_updates_and_scales_derivatives(monkeypatch):
    arm = audit.parent.source.panel.prior.build_arm()
    seed = [0.]*6
    end = [.1]*6
    monkeypatch.setattr(audit.servo,"requested_torque",lambda *args: np.zeros(6))
    steps=[]
    def static_step(arm,q,v,applied,dt):
        steps.append(dt)
        return q,v
    monkeypatch.setattr(audit.servo,"midpoint_step",static_step)
    q = audit.replay(arm,seed,end,[.5,0.,0.],8)
    h = audit.replay(arm,seed,end,[.5,0.,0.],16)
    assert len(steps)==(8+16)*8 and set(steps)=={1/256}
    assert h["trace"][-1]["time_s"]==.5
    for a,b in zip(q["trace"],h["trace"][::2],strict=True):
        assert a["reference_q_rad"] == b["reference_q_rad"]
        np.testing.assert_allclose(a["reference_qd_rad_s"],np.array(b["reference_qd_rad_s"])*2)
        np.testing.assert_allclose(a["reference_qdd_rad_s2"],np.array(b["reference_qdd_rad_s2"])*4)


def test_eligibility_requires_both_goals_and_retains_no_paths(tmp_path):
    rows=[dict(design=n,method=m,goal_m=g,status="abstained" if m=="baseline" else "pass")
          for n in ("short","nominal","long") for m in ("baseline","adapted") for g in audit.REQUIRED_GOALS]
    rows[-1]["status"]="fail"
    assert audit.select(rows,"status")==[dict(design=n,method="adapted") for n in ("short","nominal")]
    with pytest.raises(ValueError,match="roster"):
        audit.select(rows[:-1],"status")
    f=tmp_path/"bad"
    f.write_text("{}")
    with pytest.raises(ValueError,match="archive"):
        audit.study(f)
