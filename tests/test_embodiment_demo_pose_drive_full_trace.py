import json
import math
import numpy as np
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_demo_pose_drive_full_trace as m

PATH=m.wall.base.tracking.parent.source.DATA/"embodiment-demo-pose-drive-full-trace-v1.json"


def test_exact_regeneration_and_source_identity():
    report=m.study()
    assert PATH.read_bytes()==(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    old=m.wall.payload.load(m.PARENT,m.SHA)
    assert {(r["design_sha256"],r["source_joint_records_sha256"],r["parent_trace_sha256"]) for r in report["cases"]}=={
        (r["design_sha256"],r["source_joint_records_sha256"],r["trace_sha256"]) for r in old["cases"]}
    assert len(report["cases"])==12


def test_all_samples_and_independent_maximal_set():
    report=json.loads(PATH.read_bytes())
    for case in report["cases"]:
        rows=case["samples"]
        assert [(r["interval"],r["grid_index"]) for r in rows]==[(i,n) for i in range(3) for n in range(65)]
        assert len({r["time_s"] for r in rows})==193
        for pid,p in report["parts"].items():
            coords=np.array([r["rated_fractions"][pid] for r in rows])
            np.testing.assert_array_equal(coords,[[abs(r["torque_nm"])/p["nominal_torque_nm"],
                                                   abs(r["speed_rad_s"])/p["nominal_speed_rad_s"]] for r in rows])
            diff=coords[:,None,:]-coords[None,:,:]
            dominated=np.any(np.all(diff>=0,axis=2)&np.any(diff>0,axis=2),axis=0)
            assert list(np.flatnonzero(~dominated))==case["maximal_sample_indices"]


def test_independent_quintic_speed_and_point_force_witness():
    report=json.loads(PATH.read_bytes())
    schedule=m.wall.payload.load(m.wall.base.tracking.PARENT,m.wall.base.tracking.SHA)
    for base,loaded in zip(report["cases"][::2],report["cases"][1::2],strict=True):
        arm=m.wall.section_arm(m.wall.design(base["change_m"],4),(50,70,base["wall_mm"]))
        route=next(r for r in schedule["cases"] if r["change_m"]==base["change_m"])
        a,b=[np.array(r["solution"]["q_rad"]) for r in route["records"][:2]]
        dt=schedule["knots"][1]["t_s"]-schedule["knots"][0]["t_s"]
        def q(t):
            u=t/dt
            return a+(b-a)*(6*u**5-15*u**4+10*u**3)
        row=loaded["samples"][23]
        t=row["time_s"]
        h=3e-5
        before=forward_kinematics(arm,q(t-h)).tool_position()
        after=forward_kinematics(arm,q(t+h)).tool_position()
        pose=forward_kinematics(arm,q(t))
        point=pose.tool_position()
        acceleration=(before+after-2*point)/h**2
        axis=pose.joint_axes["j2_shoulder"]
        lever=point-pose.joint_origins["j2_shoulder"]
        expected=axis@np.cross(lever,.25*(acceleration-gravity_vector()))
        assert math.isclose((q(t+h)[1]-q(t-h)[1])/(2*h),row["speed_rad_s"],abs_tol=1e-8)
        assert math.isclose(expected,row["torque_nm"]-base["samples"][23]["torque_nm"],abs_tol=2e-7)
