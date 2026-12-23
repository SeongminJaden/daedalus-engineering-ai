import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_demo_pose_beam as m

base=m.payload.base
demo=base.tracking.parent.source.demo


def test_static_payload_increment_matches_cantilever_tip_wrench():
    src=m.payload.load(base.tracking.PARENT,base.tracking.SHA)
    arm=demo.build_arm()
    props=m.section(arm)
    q=np.array(src["cases"][1]["records"][0]["solution"]["q_rad"])
    state=(q,q*0,q*0)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    baseline=base.inverse_dynamics(arm,*state,base.DENSITY)
    _,g,_=m.payload.point_terms(arm,q,q*0,.25,m.payload.TCP)
    a=m.response(arm,props,state,0.,baseline,elbow)
    b=m.response(arm,props,state,.25,baseline+g,elbow)
    fk=forward_kinematics(arm,q)
    frame=fk.link_transforms["forearm"]
    tcp=frame[:3,:3].T@(fk.tool_position()-frame[:3,3])
    force=frame[:3,:3].T@(.25*gravity_vector())
    L=props["length_m"]
    moment=np.cross(tcp-[L,0.,0.],force)
    expected=[0.,(force[1]*L**3/3+moment[2]*L**2/2)/props["ei_z_nm2"],
                 (force[2]*L**3/3-moment[1]*L**2/2)/props["ei_y_nm2"]]
    np.testing.assert_allclose(np.subtract(b["tip_local_m"],a["tip_local_m"]),expected,rtol=1e-11,atol=1e-15)
    np.testing.assert_allclose(np.subtract(b["root_moment_nm"],a["root_moment_nm"]),np.cross(tcp,force),atol=1e-12)


def test_inconsistent_elbow_torque_rejected():
    arm=demo.build_arm()
    zero=np.zeros(arm.dof)
    with pytest.raises(ValueError,match="elbow torque"):
        m.response(arm,m.section(arm),(zero,zero,zero),0.,np.full(arm.dof,100.),2)


def test_archived_peak_witnesses_replay():
    src=m.payload.load(base.tracking.PARENT,base.tracking.SHA)
    doc=json.loads((base.tracking.parent.source.DATA/"embodiment-demo-pose-beam-v1.json").read_bytes())
    for case,old in zip(doc["cases"],src["cases"],strict=True):
        arm=demo._changed_forearm_length(demo.build_arm(),case["change_m"])
        for mass,metrics in case["metrics_by_kg"].items():
            assert metrics["count"]==771 and metrics["max_projection_error_nm"]<1e-8
            for key,w in metrics["peaks"].items():
                i=w["interval"]
                q0,q1=[np.array(r["solution"]["q_rad"]) for r in old["records"][i:i+2]]
                dt=src["knots"][i+1]["t_s"]-src["knots"][i]["t_s"]
                q,v,a=base.state(q0,q1,w["fraction"],dt)
                M,g,c=m.payload.point_terms(arm,q,v,float(mass),m.payload.TCP)
                tau=base.inverse_dynamics(arm,q,v,a,base.DENSITY)+M@a+g+c
                actual=m.response(arm,case["section"],(q,v,a),float(mass),tau,2)
                assert actual[key]==pytest.approx(w[key],rel=1e-12)
