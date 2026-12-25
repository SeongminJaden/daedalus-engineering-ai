import json
import numpy as np
from core.assembly.statics import gravity_vector,joint_torques
from projects.manipulator import embodiment_bayonet_second_mark_postures as study


def test_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_roster_control_and_independent_static_virtual_work():
    d=json.loads(study.ARCHIVE.read_bytes())
    old=study.source.radial.previous.pinned(study.duration.second.ARCHIVE,study.duration.SHA)
    assert len({tuple(r["offsets_rad"]) for r in d["rows"]})==len(d["rows"])==9
    base=d["rows"][d["baseline_index"]]
    assert base["seed_rad"]==old["start"]["q_rad"] and base["ik"]==old["second_mark"]["ik"]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    for r in d["rows"]:
        if r["loads"] is not None:
            q=r["ik"]["retarget_q_rad"]
            expected=joint_torques(arm,q,2700.,d["payload_kg"]*gravity_vector())
            np.testing.assert_allclose(expected,r["loads"]["torque_nm"],atol=1e-10,rtol=0)
            assert r["checks"]["torque"]==(max(abs(expected))<=3.5)
            assert len(r["pairs"])==10 and all(r["checks"].values())==(r["status"]=="static_pass")


def test_selection_and_no_motion_claim():
    d=json.loads(study.ARCHIVE.read_bytes())
    candidates=[(r["change_rad"],i) for i,r in enumerate(d["rows"]) if r["status"]=="static_pass"]
    assert d["selected_index"]==(min(candidates)[1] if candidates else None)
    assert study.select([dict(status="ik_failed")]) is None
    assert d["path"] is d["dynamic_release"] is d["contact"] is None
