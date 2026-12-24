import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics, joint_torques, STANDARD_GRAVITY
from projects.manipulator import embodiment_shelf_clone_start_roster as study


def test_reproduces_four_roster_rows_without_rollout(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("static roster must not run dynamics or request a policy action")
    seq=study.prior.sequence
    monkeypatch.setattr(seq.loaded,"phase",forbidden)
    monkeypatch.setattr(study.prior.first.source.prior,"issue",forbidden)
    r=study.audit()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert [x["name"] for x in r["rows"]]==["original","wrist_pitch_minus","wrist_pitch_plus","elbow_reflected"]
    assert [x["name"] for x in r["rows"] if x["passes"]]==[r["selected"]]==["wrist_pitch_minus"]
    assert not r["original_sequence_pass"] and not r["rows"][0]["checks"]["clearance"]
    assert all(len(x["stock"])==10 for x in r["rows"])


def test_fk_and_independent_payload_virtual_work():
    r=json.loads(study.ARCHIVE.read_bytes())
    arm=study.prior.sequence.loaded.assembly()
    for row in r["rows"]:
        q=np.array(row["ik"]["retarget_q_rad"])
        def tcp(p):
            return forward_kinematics(arm,p).tool_position()
        assert math.dist(tcp(q),r["target_m"])==pytest.approx(row["ik"]["retarget_error_m"])
        # Gradient of m*g*y (base +Y is up) with respect to six joint angles.
        grad=np.array([(tcp(q+eps)[1]-tcp(q-eps)[1])/2e-6 for eps in 1e-6*np.eye(6)])
        tau=joint_torques(arm,q,2700.)+r["payload_kg"]*STANDARD_GRAVITY*grad
        np.testing.assert_allclose(tau,row["static"]["holding_nm"],atol=2e-8,rtol=0)


def test_selection_rule_and_no_pass():
    rows=[dict(name="unqualified",passes=False,joint_delta_norm_rad=0),
          dict(name="farther",passes=True,joint_delta_norm_rad=2),
          dict(name="closer",passes=True,joint_delta_norm_rad=1),
          dict(name="tie",passes=True,joint_delta_norm_rad=1)]
    assert study.select(rows)=="closer"
    assert study.select(rows[:1]) is None
