import numpy as np
import pytest
from projects.manipulator import embodiment_short_duration_refinement as audit


def refs():
    return {"trace":[dict(time_s=i/32,q_rad=[0.]*6,qd_rad_s=[0.]*6,reference_q_rad=[i/100]*6,
                          reference_qd_rad_s=[0.]*6,reference_qdd_rad_s2=[0.]*6) for i in range(17)]}


@pytest.mark.parametrize("hz",[256,512])
def test_refines_only_plant_clock(monkeypatch,hz):
    arm=audit.parent.source.panel.prior.build_arm()
    updates,steps=[],[]
    def command(arm,q,v,acc):
        updates.append(acc.copy())
        return acc
    def step(arm,q,v,applied,dt):
        steps.append((applied.copy(),dt))
        return q,v
    monkeypatch.setattr(audit.servo,"requested_torque",command)
    monkeypatch.setattr(audit.servo,"midpoint_step",step)
    result=audit.replay(arm,[0.]*6,[.5,.15,0.],refs(),hz)
    assert len(updates)==16 and len(steps)==hz//2 and result["trace"][-1]["time_s"]==.5
    assert set(dt for _,dt in steps)=={1/hz}
    for i,acc in enumerate(updates):
        np.testing.assert_allclose(acc,[36*i/100]*6)
        for actual,_ in steps[i*(hz//32):(i+1)*(hz//32)]:
            np.testing.assert_allclose(actual,np.clip(acc,-4,4))


def test_clock_and_lineage_refusal(tmp_path):
    arm=audit.parent.source.panel.prior.build_arm()
    bad=refs()
    bad["trace"][1]["time_s"]=1/64
    with pytest.raises(ValueError,match="clock"):
        audit.replay(arm,[0.]*6,[0.]*3,bad)
    p=tmp_path/"source"
    p.write_text("{}")
    with pytest.raises(ValueError,match="duration report"):
        audit.study(p)
