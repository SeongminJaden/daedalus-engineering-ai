import json
import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_demo_pose_schedule as m


def test_archive_exact_and_fk_matches_targets():
    d=m.study()
    assert (m.source.DATA/"embodiment-demo-pose-schedule-v1.json").read_bytes()==(
        json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert d["split"]=="development" and len(d["cases"])==2
    for case in d["cases"]:
        arm=m.source.demo._changed_forearm_length(m.source.demo.build_arm(),case["change_m"])
        seed=list(m.source.demo.SEED)
        for k,r in zip(d["knots"],case["records"],strict=True):
            assert r["status"]=="accepted" and r["solution"]["seed_q_rad"]==seed
            seed=r["solution"]["q_rad"]
            tcp=forward_kinematics(arm,seed).tool
            assert np.linalg.norm(tcp[:3,3]-k["xyz_m"])<m.POS_TOL
            expected=Rotation.from_euler("x",k["rotation_vector_rad"][0])
            assert (expected.inv()*Rotation.from_matrix(tcp[:3,:3])).magnitude()<m.ANG_TOL


def test_quintic_extrema_match_polynomial_grid():
    t=np.linspace(0,1,20001)
    r=m.quintic_interval([0.]*6,[.2]*6,.35)
    assert max(r["peak_abs_speed_rad_s"])==pytest.approx(max(30*t**2*(1-t)**2)*.2/.35)
    assert max(r["peak_abs_acceleration_rad_s2"])==pytest.approx(max(abs(60*t-180*t**2+120*t**3))*.2/.35**2)
    assert not r["speed_pass"] and not r["acceleration_pass"]


def test_unreachable_knot_blocks_successor():
    k=dict(t_s=0.,xyz_m=[3.,0.,0.],rotation_vector_rad=[0.,0.,0.])
    rows=m.solve_knots(m.source.demo.build_arm(),[k,dict(k,t_s=.35,xyz_m=[.45,.22,0.])])
    assert rows[0]["status"]=="ik_failed" and rows[0]["solution"]["position_error_m"]>1.
    assert rows[1]["status"]=="blocked_after_failed_knot" and rows[1]["preceding_interval"] is None
