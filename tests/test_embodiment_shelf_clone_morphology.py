import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from scipy.spatial import ConvexHull
from projects.manipulator import embodiment_shelf_clone_morphology as study


def test_archive_and_no_bypassed_gate(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("IK, simulation or successor execution after abstention")
    monkeypatch.setattr(study.sequence.sites.ik,"solve_position",forbidden)
    monkeypatch.setattr(study.sequence.loaded,"phase",forbidden)
    monkeypatch.setattr(study.sequence,"continuation",forbidden)
    r=study.audit()
    assert (json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    rows=r["nominal"]["rows"]
    assert [x["status"] for x in rows]==["abstained","blocked_by_predecessor","blocked_by_predecessor"]
    assert all(x["run"] is None for x in rows)
    assert all(x["request"] is None for x in rows[1:])


def test_common_seed_and_independent_support_margin():
    r=json.loads(study.ARCHIVE.read_bytes())
    policy=json.loads(study.first.source.ARCHIVE.read_bytes())
    planes=ConvexHull(policy["model"]["support"]).equations
    short,*_=study.sequence.sites.short.sources()
    nominal=study.sequence.loaded.assembly()
    for arm,key in ((short,"short"),(nominal,"nominal")):
        tip=forward_kinematics(arm,r["common_seed_rad"]).tool_position()
        np.testing.assert_array_equal(tip,r[key]["start_tcp_m"])
        assert study.digest(arm.model_dump(mode="json"))==r[key]["design_sha256"]
        displacement=np.subtract(r["nominal"]["rows"][0]["goal_m"],tip)
        margin=float(max(planes[:,:3]@displacement+planes[:,3]))
        if key=="nominal":
            assert margin==pytest.approx(r[key]["rows"][0]["decision"]["max_signed_facet_distance_m"])
            assert margin>0
        else:
            assert margin==pytest.approx(r[key]["rows"][0]["gate_distance_m"])
            assert margin<0 and r[key]["sequence_pass"] is True
    assert math.dist(r["nominal"]["start_tcp_m"],r["short"]["start_tcp_m"])==pytest.approx(.02)


def test_mismatched_nominal_assembly_refused(monkeypatch):
    short,*_=study.sequence.sites.short.sources()
    monkeypatch.setattr(study.sequence.loaded,"assembly",lambda:short)
    with pytest.raises(ValueError,match="morphology"):
        study.audit()
