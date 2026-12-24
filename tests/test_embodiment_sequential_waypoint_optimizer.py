import hashlib
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_sequential_waypoint_optimizer as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-waypoint-optimizer-v1.json")


def test_wall_projection_separation_and_contact():
    stock=study.prior.prior.prior.prior.parent.stock
    link=stock.build_arm().link("forearm")
    boxes=[study.walls(link)]*2
    pose=np.eye(4)
    shifted=pose.copy()
    shifted[0,3]=link.length_m+.003
    assert study.sat_gap([pose,shifted],boxes)==pytest.approx(.003)
    shifted[0,3]-=.003
    assert study.sat_gap([pose,shifted],boxes)==pytest.approx(0,abs=1e-12)
    assert study.sat_gap([pose,pose],boxes)<0


def test_budget_exact_checks_and_unchanged_suffix():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="842fbccf37daa3e017d695159d3c1b3a06d93544c4d54d48354d075485f66e09"
    r=json.loads(raw)
    assert len(r["evaluations"])<=study.MAX_EVAL and r["iterations"]<=55
    assert max(e["minimum_gap_m"] for e in r["evaluations"] if e["minimum_gap_m"] is not None)==r["selected"]["minimum_gap_m"]
    old,new=r["checks"]["unmodified"],r["checks"]["optimizer"]
    assert len(new["keys"])==57 and new["grid"]==old["grid"]
    assert new["keys"][0]==old["keys"][0] and new["keys"][32:]==old["keys"][32:]
    for case in (old,new):
        rows=[r["states"][k] for k in case["keys"]]
        assert all(s["within_limits"] and len(s["pairs"])==10 for s in rows)
        failures=[i for i,s in zip(case["grid"],rows,strict=True)
                  if any(p["status"]!="positive_gap" for p in s["pairs"])]
        assert failures==case["failed_indices"] and case["passes"]==(not failures)
