import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, position_jacobian
from projects.manipulator import embodiment_behavior_clone_compensated_access as m


def test_default_reproduces_original_mismatch():
    original=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    assert m.loaded.study()==original
    old=original["loaded"]["approach"]
    assert old["failure"]["failed_joints"]==["j5_wrist_pitch"]
    assert any(f["observed"]=="envelope_overlap" for f in old["clearance"]["failed"])


def test_rate_contrast_and_confirmed_release_state():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-compensated-access-v1.json").read_text())
    m.fb.bc.verify(doc)
    for name in ("mismatch_192","mismatch_384"):
        row=doc["rows"][name]
        assert row["controller_payload_kg"]==0. and row["loaded"]["hold"] is None
        assert row["loaded"]["approach"]["failure"]["failed_joints"]==["j5_wrist_pitch"]
        assert row["summary"]["first_overlap"]["observed"]=="envelope_overlap"
    row=doc["rows"]["matched_192"]
    assert row["controller_payload_kg"]==doc["plant_payload_kg"]
    hold=row["loaded"]["hold"]
    assert hold["termination"]=="confirmed" and hold["clearance"]["observed_sampled_pass"]
    _,_,_,_,_,arm,_=m.loaded.model.source.matched.inputs()
    q,v=[np.array(row["loaded"]["release_state"][k]) for k in ("q_rad","v_rad_s")]
    archive=m.fb.dynamics.load(m.loaded.settle.replay.SOURCE,m.loaded.settle.replay.SOURCE_SHA)
    target=archive["routes"]["direct"]["knots_rad"][-1]
    assert np.linalg.norm(forward_kinematics(arm,q).tool_position()-forward_kinematics(arm,target).tool_position())==pytest.approx(hold["trace"][-1]["position_norm_m"])
    assert np.linalg.norm(position_jacobian(arm,q)@v)==pytest.approx(hold["trace"][-1]["speed_m_s"])
