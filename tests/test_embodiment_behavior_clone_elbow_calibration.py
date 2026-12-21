from itertools import product
import json
import numpy as np
import pytest
from core.assembly import position_jacobian,gravity_vector
from projects.manipulator import embodiment_behavior_clone_elbow_calibration as m


def test_joint_offset_identifiability():
    rank,pinv=m.regression([[1,2,1,0],[1,2,0,1]]*3)
    assert rank==2 and pinv is None
    doc=m.study()
    fb=m.payload.prior.fb
    assert doc==json.loads((fb.bc.ROOT/"embodiment-behavior-clone-elbow-calibration-v1.json").read_text())
    c=doc["shoulder_and_elbow"]
    assert c["rank"]==4 and c["estimates"]==pytest.approx([doc["true_forearm_mass_kg"],.25,.05,-.03])
    assert len(doc["fit_poses"])==3 and len(doc["validation_poses"])==11
    assert set(doc["fit_poses"]).isdisjoint(doc["validation_poses"])


def test_exhaustive_noise_corners_check_every_validation_joint():
    prior=m.payload.prior
    doc=m.study()
    parent=prior.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    pool=prior.fb.dynamics.load(m.payload.bias.SOURCE,parent["pose_pool_file_sha256"])
    _,_,_,_,arm,_,_=prior.previous.inputs()
    poses={r["pose_sha256"]:r["q_rad"] for r in pool["validation"]}
    poses[pool["fit_pose_sha256"]]=pool["fit_q_rad"]
    for k in ("shoulder_only","shoulder_and_elbow"):
        c=doc[k]
        x=np.array(c["design_matrix"])
        y=np.array(c["background_subtracted_readings_nm"])
        deltas=[]
        nominal=np.linalg.lstsq(x,y,rcond=None)[0]
        for signs in product((-1,1),repeat=len(y)):
            noisy=np.linalg.lstsq(x,y+np.array(signs)*m.NOISE_NM,rcond=None)[0]
            deltas.append((noisy-nominal)[:2])
        for v in c["validation"]:
            q=poses[v["pose_sha256"]]
            _,f=prior.hold_model(arm,q)
            s=np.column_stack([f,-position_jacobian(arm,q).T@gravity_vector()])
            expected=np.max(abs(s@np.array(deltas).T),axis=1)
            np.testing.assert_allclose(expected,v["worst_noise_error_by_joint_nm"],atol=1e-12)
