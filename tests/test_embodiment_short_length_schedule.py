import numpy as np
import pytest
from projects.manipulator import embodiment_short_length_schedule as study


def test_clock_parity_and_derivative_scaling(monkeypatch):
    arm=study.lengths.source.panel.prior.build_arm()
    seed=[0.]*6
    end=[.1,-.1,.1,0.,0.,.1]
    goal=[.5,.15,0.]
    increments=[]
    def step(arm,q,v,tau,dt):
        increments.append(dt)
        return q,v
    monkeypatch.setattr(study.servo,"midpoint_step",step)
    monkeypatch.setattr(study.servo,"requested_torque",lambda arm,q,v,a:np.array(a))
    original=study.duration.replay(arm,seed,end,goal,16)
    assert study.replay(arm,seed,end,goal,16)==original
    increments.clear()
    extended=study.replay(arm,seed,end,goal,20)
    assert increments==[1/256]*160
    assert len(extended["trace"])==21 and extended["trace"][-1]["time_s"]==.625
    for a,b in zip(original["trace"][::4],extended["trace"][::5],strict=True):
        assert a["reference_q_rad"]==b["reference_q_rad"]
        np.testing.assert_allclose(b["reference_qd_rad_s"],.8*np.array(a["reference_qd_rad_s"]))
        np.testing.assert_allclose(b["reference_qdd_rad_s2"],.64*np.array(a["reference_qdd_rad_s2"]))


def test_selection_requires_all_six_and_chooses_shortest():
    rows=[dict(offset_m=o,index=i,status_500ms="pass",status_625ms="pass")
          for o in study.lengths.OFFSETS_M for i in (0,1)]
    assert study.choose(rows)==500
    rows[-1]["status_500ms"]="fail"
    assert study.choose(rows)==625
    rows[0]["status_625ms"]="abstained"
    assert study.choose(rows) is None
    with pytest.raises(ValueError,match="roster"):
        study.choose(rows[:-1])


def test_changed_input_rejected(tmp_path):
    p=tmp_path/"untrusted"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        study.study(p)
