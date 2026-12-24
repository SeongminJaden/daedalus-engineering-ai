import hashlib
import json
import numpy as np
from projects.manipulator import embodiment_sequential_waypoint_detour as detour

ARCHIVE=detour.SOURCE_PATH.with_name("embodiment-sequential-waypoint-detour-v1.json")


def test_original_endpoints_and_fixed_offsets():
    r=json.loads(ARCHIVE.read_bytes())
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()=="fc19a796757e4d7e9d603dea056a5c525013e32bf3373fd108a16d3fd69ee7b6"
    assert r["original_observed_interference_ticks"]==list(range(8,16))
    a,b,c=r["joint_knots"]
    for row,(label,j,d) in zip(r["candidates"],detour.ROSTER,strict=True):
        assert row["label"]==label
        samples=[r["states"][k]["q_rad"] for k in row["states"]]
        assert len(samples)==33 and [samples[i] for i in (0,16,32)]==[a,b,c]
        mid=(np.array(a)+b)/2
        if j is not None:
            mid[j]+=d
        np.testing.assert_array_equal(samples[8],mid)
        assert samples[16:]==[r["states"][k]["q_rad"] for k in r["candidates"][0]["states"][16:]]


def test_all_failures_preserved_and_critical_pair_rechecked():
    r=json.loads(ARCHIVE.read_bytes())
    for cand in r["candidates"]:
        failed=[]
        for i,key in enumerate(cand["states"]):
            row=r["states"][key]
            assert len({tuple(p["pair"]) for p in row["pairs"]})==10
            if any(p["status"]!="positive_gap" for p in row["pairs"]):
                failed.append(i)
        assert failed==cand["failed_indices"] and cand["passes"]==(not failed)
    row=r["states"][r["candidates"][0]["states"][r["candidates"][0]["failed_indices"][0]]]
    stock=detour.prior.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    values=stock.geometry.contacts(arm,row["q_rad"],stock.geometry.cad.require_kernel())
    assert row["pairs"]==[{k:v for k,v in p.items() if k!="adjacent"} for p in values if not p["adjacent"]]
