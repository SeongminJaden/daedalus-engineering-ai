import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_demo_pose_midload as m

PATH=m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-midload-v1.json"


def test_exact_regeneration_and_complete_five_objective_front():
    d=m.study()
    assert PATH.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert len(d["cases"])==6 and all(len(c["samples"])==195 for c in d["cases"])
    values=np.array([c["objective_values"] for c in d["cases"]])
    differences=values[:,None,:]-values[None,:,:]
    dominated=((differences<=0).all(axis=2)&(differences<0).any(axis=2)).any(axis=0)
    assert not dominated.any() and set(d["nondominated_designs"])=={c["design_sha256"] for c in d["cases"]}


def test_archived_endpoint_parity_and_target_lineage():
    d=json.loads(PATH.read_bytes())
    parent=m.wall.payload.load(m.prior.TRACE,m.prior.SHA)
    for c in d["cases"]:
        ends=[next(t for t in parent["cases"] if t["design_sha256"]==c["design_sha256"] and t["payload_kg"]==mass)
              for mass in (0.,.25)]
        for e,link in zip(ends,c["endpoint_controls"],strict=True):
            assert e["samples_sha256"]==link["shoulder_samples_sha256"]
            assert e["source_joint_records_sha256"]==c["source_joint_records_sha256"]
        for p,lo,hi in zip(c["samples"],ends[0]["samples"],ends[1]["samples"],strict=True):
            assert p["time_s"]==lo["time_s"]==hi["time_s"]
            assert p["shoulder_torque_nm"]==pytest.approx((lo["torque_nm"]+hi["torque_nm"])/2,abs=1e-12,rel=0)


def test_cartesian_virtual_work_and_beam_peak_witnesses():
    d=json.loads(PATH.read_bytes())
    route=m.wall.payload.load(m.wall.base.tracking.PARENT,m.wall.base.tracking.SHA)
    for c in d["cases"]:
        arm=m.wall.section_arm(m.wall.design(c["change_m"],4),(50,70,c["wall_mm"]))
        case=next(r for r in route["cases"] if r["change_m"]==c["change_m"])
        for ix in set(c["peak_indices"][2:]):
            row=c["samples"][ix]
            i=row["interval"]
            q0,q1=[np.array(r["solution"]["q_rad"]) for r in case["records"][i:i+2]]
            dt=route["knots"][i+1]["t_s"]-route["knots"][i]["t_s"]
            u=row["grid_index"]/64
            q,v,a=m.wall.base.state(q0,q1,u,dt)
            h=3e-5
            def xyz(f):
                x=q0+(q1-q0)*(6*f**5-15*f**4+10*f**3)
                return forward_kinematics(arm,x).tool_position()
            fk=forward_kinematics(arm,q)
            p=fk.tool_position()
            accel=(xyz(u+h/dt)+xyz(u-h/dt)-2*p)/h**2
            lever=p-fk.joint_origins["j2_shoulder"]
            added=fk.joint_axes["j2_shoulder"]@np.cross(lever,.125*(accel-gravity_vector()))
            tau=m.wall.base.inverse_dynamics(arm,q,v,a,2700.)
            assert math.isclose(row["shoulder_torque_nm"],tau[1]+added,abs_tol=1e-7)
            distributed=m.wall.beam.beam.inertia.distributed.loads(arm,q,v,a,.125,(0.,0.,0.))
            props=c["section"]
            _,tip=m.wall.beam.beam.tip_response(props["length_m"],props["ei_y_nm2"],props["ei_z_nm2"],distributed,quadrature=True)
            assert row["tip_displacement_m"]==pytest.approx(np.linalg.norm(tip),abs=1e-16)
            stress=m.wall.beam.beam.corners(arm.link("forearm"),distributed["total_root_force_n"],distributed["total_root_moment_nm"])
            assert row["peak_stress_pa"]==pytest.approx(max(map(abs,stress.values())),rel=1e-12)
