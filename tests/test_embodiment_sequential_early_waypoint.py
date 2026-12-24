import hashlib
import json
import numpy as np
from projects.manipulator import embodiment_sequential_early_waypoint as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-early-waypoint-v1.json")


def test_source_knot_and_all_fixed_endpoints():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="85eb06132596098bdb5e5690e4335e1a52996fbb93739c1cfde957d8d24811d6"
    result=json.loads(raw)
    old=json.loads(study.SOURCE_PATH.read_bytes())
    selected=next(c for c in old["candidates"] if c["failed_indices"]==[3])
    grid=result["parent_indices"]
    assert len(grid)==41 and result["identities"]==old["identities"]
    assert len(result["cases"])==4
    for case,offset in zip(result["cases"],((0,0),*study.OFFSETS),strict=True):
        keys=case["state_ids"]
        assert keys[0]==selected["states"][0] and keys[16:]==selected["states"][8:]
        expected=np.array(old["states"][selected["states"][3]]["q_rad"])
        expected[1:3]+=offset
        np.testing.assert_array_equal(result["states"][keys[grid.index(3)]]["q_rad"],expected)
        if case["role"]=="parent_control":
            assert [keys[grid.index(i)] for i in range(33)]==selected["states"]


def test_failures_and_peak_witness():
    result=json.loads(ARCHIVE.read_bytes())
    for case in result["cases"]:
        rows=[result["states"][k] for k in case["state_ids"]]
        assert all(r["within_limits"] and len(r["pairs"])==10 for r in rows)
        failed=[i for i,r in zip(result["parent_indices"],rows,strict=True)
                if any(p["status"]!="positive_gap" for p in r["pairs"])]
        assert failed==case["failed_parent_indices"] and case["passes"]==(not failed)
    witness=max(rows,key=lambda r:max(p["common_volume_mm3"] for p in r["pairs"]))
    stock=study.prior.prior.prior.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    pairs=stock.geometry.contacts(arm,witness["q_rad"],stock.geometry.cad.require_kernel())
    assert [{k:v for k,v in p.items() if k!="adjacent"} for p in pairs if not p["adjacent"]]==witness["pairs"]
