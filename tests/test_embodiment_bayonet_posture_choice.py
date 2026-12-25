import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from core.assembly.statics import joint_torques, gravity_vector
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_posture_choice as study


def test_exact_reproduction_without_contact_rollout(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Static posture search ran contact simulation")
    monkeypatch.setattr(study.governor,"simulate",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",", ":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_full_roster_control_and_unique_choice():
    d = json.loads(study.ARCHIVE.read_bytes())
    rows = d["rows"]
    assert {(r["elbow_offset_rad"], r["wrist_pitch_offset_rad"]) for r in rows} == {
        (e,w) for e in (-.75,0,.75) for w in (-.75,0,.75)}
    assert len(rows)==9
    assert rows[4]["load"]["capacity_n"] == pytest.approx(.20058675890704616)
    assert [i for i,r in enumerate(rows) if r["eligible"]] == [d["selected_index"]] == [8]
    assert all(len(r["geometry"]["pairs"]) == 10 for r in rows)
    assert d["preparation_path"] is d["contact_tracking"] is None


def test_independent_virtual_work_at_selected_pose():
    d=json.loads(study.ARCHIVE.read_bytes())
    r=d["rows"][d["selected_index"]]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,3.5))
    q=np.asarray(r["ik"]["q_rad"])
    tcp=lambda p: forward_kinematics(arm,p).tool_position()
    assert np.linalg.norm(tcp(q)-d["target_m"]) <= d["tolerance_m"]
    grad=np.array([(tcp(q+e)[1]-tcp(q-e)[1])/2e-6 for e in np.eye(6)*1e-6])
    torque=joint_torques(arm,q,2700.,.125*gravity_vector())+grad*.75
    assert torque == pytest.approx(r["load"]["torque_at_request_nm"], abs=1e-8)
    assert max(abs(torque)) < d["cap_nm"]
