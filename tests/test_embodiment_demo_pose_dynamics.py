import json
import numpy as np
import pytest
from core.assembly import joint_torques
from projects.manipulator import embodiment_demo_pose_dynamics as m


def test_quintic_analytic_rates_and_rest():
    left,right=np.zeros(6),np.arange(6)*.1
    dt=.35
    q,v,a=m.state(left,right,.25,dt)
    eps=1e-5
    qm,vm,_=m.state(left,right,.25-eps,dt)
    qp,vp,_=m.state(left,right,.25+eps,dt)
    np.testing.assert_allclose(v,(qp-qm)/(2*eps*dt))
    np.testing.assert_allclose(a,(vp-vm)/(2*eps*dt))
    for u in (0,1):
        _,v,a=m.state(left,right,u,dt)
        assert not v.any() and not a.any()


def test_interval_rest_gravity_and_nonzero_motion(monkeypatch):
    monkeypatch.setattr(m,"GRIDS",(5,))
    demo=m.tracking.parent.source.demo
    arm=demo.build_arm()
    src=json.loads((m.tracking.parent.source.DATA/m.tracking.PARENT).read_bytes())
    records=src["cases"][1]["records"][:2]
    trace=m.sample(arm,records,src["knots"][:2])
    for index, r in zip([0,-1],records,strict=True):
        point=trace[index]
        assert point["torque_nm"]==point["gravity_nm"] and not any(point["joint_power_w"])
        np.testing.assert_allclose(point["torque_nm"],joint_torques(arm,r["solution"]["q_rad"],2700.))
    assert max(map(abs,trace[1]["motion_nm"]))>1e-3
    assert trace[1]["net_power_w"][0]==pytest.approx(sum(trace[1]["joint_power_w"]))


def test_archive_witness_recomputed_and_nested_peaks():
    directory=m.tracking.parent.source.DATA
    src=json.loads((directory/m.tracking.PARENT).read_bytes())
    archived=json.loads((directory/"embodiment-demo-pose-dynamics-v1.json").read_bytes())
    for k,case in enumerate(archived["cases"]):
        demo=m.tracking.parent.source.demo
        arm=demo._changed_forearm_length(demo.build_arm(),case["change_m"])
        assert case["design_sha256"]==demo._digest(arm.model_dump(mode="json"))
        for key in ("torque_nm","gravity_nm","motion_nm","joint_power_w","net_power_w"):
            peaks=[case["grids"][str(g)][key]["peak_abs"] for g in m.GRIDS]
            assert np.all(np.diff(peaks,axis=0)>=0)
        w=case["grids"]["257"]["torque_nm"]["witness"]
        i=w["interval"]
        q0,q1=[np.array(r["solution"]["q_rad"]) for r in src["cases"][k]["records"][i:i+2]]
        dt=src["knots"][i+1]["t_s"]-src["knots"][i]["t_s"]
        q,v,a=m.state(q0,q1,w["fraction"],dt)
        tau=m.inverse_dynamics(arm,q,v,a,m.DENSITY)
        assert tau[case["joint_names"].index(w["joint"])]==pytest.approx(w["signed_value"])


def test_time_weighting_for_unequal_interval_durations(monkeypatch):
    monkeypatch.setattr(m,"GRIDS",(3,))
    def fixed_segment(index,start,stop,value):
        return [dict(time_s=float(t),interval=index,fraction=u,torque_nm=[value],gravity_nm=[value],
                     motion_nm=[0.],joint_power_w=[0.],net_power_w=[0.])
                for t,u in zip(np.linspace(start,stop,3),[0.,.5,1.],strict=True)]
    summary=m.summarize([fixed_segment(0,0.,1.,1.),fixed_segment(1,1.,4.,-3.)],3,["joint"])
    assert summary["torque_nm"]["rms"][0]==pytest.approx(np.sqrt(7.))
    assert summary["torque_nm"]["witness"]["signed_value"]==-3.
