import json
from pathlib import Path

import numpy as np
import pytest
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_cartesian_policy_retime as study


def test_frozen_screens_preserve_negative_controls_and_route_ordering():
    doc = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-policy-retime-v1.json"
    archive = json.loads(path.read_bytes())
    assert doc == archive
    for r,a in zip(doc["results"],archive["results"],strict=True):
        assert r["record_id"] == a["record_id"]
        for p,v in r["policies"].items():
            if r["split"]=="negative_control":
                assert v["minimum_common_segment_s"] is None and v["unassessed_segments"]==[0]
            else:
                assert v["passes_one_second"] and v["witness"]["joint"]=="j2_shoulder"
                assert v["minimum_common_segment_s"] == pytest.approx(a["policies"][p]["minimum_common_segment_s"])
                assert v["witness"]["one_percent_shorter_signed_nm"] > 10
    for p in ("teacher","clone"):
        t=[r["policies"][p]["minimum_common_segment_s"] for r in doc["results"][:4]]
        assert t[0]>t[1] and t[2]<t[3]


def test_all_joints_direct_replay_at_one_archived_boundary():
    load = study.policy.segments.load
    src = load(*study.SOURCE)
    i = 2
    r = src["records"][i]
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-policy-retime-v1.json"
    dt = json.loads(path.read_bytes())["results"][i]["policies"]["clone"]["minimum_common_segment_s"]
    bc = study.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),r["forearm_delta_m"])
    q = [np.asarray(row["retained_q_rad"]) for row in r["policies"]["clone"]["rows"]]
    peaks = [max(abs(inverse_dynamics(arm,*study.policy.segments.quintic(a,b,u,dt),2700.)))
             for a,b in zip(q,q[1:]) for u in np.linspace(0.,1.,21)]
    assert max(peaks) == pytest.approx(10.,abs=1e-9)
