import json
import math
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_inclined_datum_contact as study


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_sealed_rule_and_angle():
    d=json.loads(study.ARCHIVE.read_bytes())
    parent=study.source.radial.previous.pinned(study.selector.ARCHIVE,study.SHA)
    wall=parent["rule"]["picks"]["nominal_contact"]
    assert d["selected_wall"]==wall=="4.0"
    assert d["seal_sha256"]==study.source.digest([parent["rule"],study.SPEC,wall])
    np.testing.assert_allclose(d["normal"],[0,math.cos(math.pi/12),math.sin(math.pi/12)],atol=1e-15,rtol=0)


def test_independent_signed_plane_and_fail_closed():
    d=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    inputs=[study.source.radial.previous.pinned(study.thin_release.transition.ARCHIVE,study.thin_release.SHA),
            study.source.radial.previous.pinned(study.achieved.handoff.ARCHIVE,study.achieved.SHA)]
    for (wall,c),prefix in zip(sorted(d["cases"].items()),inputs,strict=True):
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        for name,screen in c["phase_checks"].items():
            rows=prefix[name]["run"]["trace"]
            depths=[float(np.dot(d["normal"],forward_kinematics(arm,s["q_rad"]).tool_position()-np.array(study.SPEC["point_m"]))) for s in rows]
            np.testing.assert_allclose(depths,screen["depth_m"],rtol=0,atol=1e-14)
            assert screen["clear"]==(max(depths)<=0)
        if c["status"].startswith("blocked"):
            assert c["run"] is c["metrics"] is None
        else:
            assert all(s["clear"] for s in c["phase_checks"].values()) and c["interval"]["bounds_n"][1]>=.75
            assert c["run"]["trace_sha256"]==study.source.digest(c["run"]["trace"])
            assert (c["status"]=="passed")==c["metrics"]["raw_eligible"]
