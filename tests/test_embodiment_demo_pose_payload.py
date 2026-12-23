import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_demo_pose_payload as m


def test_point_load_against_cartesian_virtual_work():
    src=m.load(m.base.tracking.PARENT,m.base.tracking.SHA)
    demo=m.base.tracking.parent.source.demo
    arm=demo.build_arm()
    records=src["cases"][1]["records"][:2]
    knots=src["knots"][:2]
    q0,q1=[np.array(r["solution"]["q_rad"]) for r in records]
    dt=.35
    u=.25
    q,v,a=m.base.state(q0,q1,u,dt)
    xyz=lambda joint: forward_kinematics(arm,joint).tool_position()
    pos=lambda t: xyz(m.base.state(q0,q1,t/dt,dt)[0])
    h=2e-5
    accel=(pos(u*dt+h)-2*pos(u*dt)+pos(u*dt-h))/h**2
    jac=np.column_stack([(xyz(q+h*d)-xyz(q-h*d))/(2*h) for d in np.eye(6)])
    base=dict(fraction=u,time_s=u*dt,interval=0,torque_nm=[0.]*6,gravity_nm=[0.]*6)
    observed=m.payload_samples(arm,records,knots,[base])
    for mass in (.125,.25):
        row=observed[mass][0]
        expected=mass*jac.T@(accel-gravity_vector())
        np.testing.assert_allclose(row["torque_nm"],expected,atol=2e-7)
        np.testing.assert_allclose(row["joint_power_w"],expected*v,atol=2e-7)
    assert observed[0.]==[base]


def test_archive_reuses_unloaded_trace_and_retains_all_masses():
    prior=m.load(m.PARENT,m.SHA)
    path=m.base.tracking.parent.source.DATA/"embodiment-demo-pose-payload-v1.json"
    data=json.loads(path.read_bytes())
    for old,c in zip(prior["cases"],data["cases"],strict=True):
        assert old["grids"]["257"]==c["metrics_by_kg"]["0.0"]
        assert [i["trace_sha256"] for i in old["intervals"]]==[i["trace_hashes_by_kg"]["0.0"] for i in c["intervals"]]
        for mass in (.125,.25):
            p=c["metrics_by_kg"][str(mass)]
            assert p["torque_nm"]["witness"]["joint"]=="j2_shoulder"
            assert abs(p["torque_nm"]["witness"]["signed_value"])>old["grids"]["257"]["torque_nm"]["peak_abs"][1]
            assert len(p["joint_power_w"]["rms"])==6


def test_mutated_parent_digest_rejected():
    with pytest.raises(ValueError,match="Unexpected source"):
        m.load(m.PARENT,"bad")


def test_loaded_witness_from_direct_point_mass_equations():
    src=m.load(m.base.tracking.PARENT,m.base.tracking.SHA)
    data=json.loads((m.base.tracking.parent.source.DATA/"embodiment-demo-pose-payload-v1.json").read_bytes())
    model=m.base.tracking.parent.source.demo
    for case,original in zip(data["cases"],src["cases"],strict=True):
        arm=model._changed_forearm_length(model.build_arm(),case["change_m"])
        metrics=case["metrics_by_kg"]["0.25"]
        for field in ("torque_nm","joint_power_w","net_power_w"):
            w=metrics[field]["witness"]
            i=w["interval"]
            q0,q1=[np.array(r["solution"]["q_rad"]) for r in original["records"][i:i+2]]
            dt=src["knots"][i+1]["t_s"]-src["knots"][i]["t_s"]
            q,v,a=m.base.state(q0,q1,w["fraction"],dt)
            inertia,gravity,bias=m.point_terms(arm,q,v,.25,m.TCP)
            tau=m.base.inverse_dynamics(arm,q,v,a,m.base.DENSITY)+inertia@a+gravity+bias
            if field=="net_power_w":
                expected=tau@v
            else:
                j=case["joint_names"].index(w["joint"])
                expected=tau[j] if field=="torque_nm" else tau[j]*v[j]
            assert expected==pytest.approx(w["signed_value"],abs=1e-11)
