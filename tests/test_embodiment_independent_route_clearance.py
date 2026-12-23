import json
from pathlib import Path
from copy import deepcopy
import numpy as np
import pytest
from projects.manipulator import embodiment_independent_route_clearance as m


def test_archive_reproduction_and_interior_sample_crosscheck():
    r = m.study()
    archive = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-route-clearance-v1.json"
    assert r == json.loads(archive.read_text())
    sampled = m.interpolated.sampled
    bc = m.route.design.prior.clone.bc
    for c in r["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        for s in c["segments"]:
            assert len(s["bounds"]) == 10
            assert s["status"] == "stock_boxes_intersect_at_endpoint"
            assert sum(b["signed_lower_m"] > 0 for b in s["bounds"]) == 9
            for b in s["bounds"]:
                if b["signed_lower_m"] <= 0:
                    continue
                for f in (.25,.5,.75):
                    q = (1-f)*np.array(b["start_q_rad"])+f*np.array(b["end_q_rad"])
                    pose = sampled.forward_kinematics(arm,q)
                    boxes = [sampled.box(pose.link_transforms[n],c["link_size_local_xyz_m"][n]) for n in b["pair"]]
                    assert sampled.box_projection_margin(*boxes[0],*boxes[1])["status"] == "separated"


def test_refuses_discontinuous_trace_and_retains_failed_segment(monkeypatch):
    source = deepcopy(m.route.design.prior.load(*m.SOURCE))
    parent = source["cases"][0]
    monkeypatch.setattr(m.route.design.prior, "load", lambda *args:source)
    parent["rows"][-1]["sequential"]["seed_q_rad"] = []
    with pytest.raises(ValueError,match="Discontinuous"):
        m.study()
    parent["rows"][-1]["status"] = "failed"
    assert m.study()["cases"][0]["segments"][-1]["bounds"] is None
