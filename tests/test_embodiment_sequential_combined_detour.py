import hashlib
import json
import numpy as np
from projects.manipulator import embodiment_sequential_combined_detour as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-combined-detour-v1.json")


def test_paired_grid_and_unchanged_second_leg():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="dee6bf1920a5f8c69a1e6b89b6512635a2c3cf49a0e26dd1aebe36b7492d0078"
    r=json.loads(raw)
    parent=study.prior.prior.parent.dynamics.paired.bundle.pinned(study.SOURCE_PATH,study.SOURCE_SHA)
    direct=parent["candidates"][0]
    assert len(r["candidates"])==4
    for offsets,cand in zip(study.OFFSETS,r["candidates"],strict=True):
        keys=cand["states"]
        assert len(keys)==33 and keys[0]==direct["states"][0] and keys[16:]==direct["states"][16:]
        for i in (0,*range(16,33)):
            assert r["states"][keys[i]]==parent["states"][keys[i]]
        mid=np.mean(r["joint_knots"][:2],axis=0)
        mid[1:3]+=offsets
        np.testing.assert_array_equal(mid,r["states"][keys[8]]["q_rad"])
        assert all(r["states"][k]["within_limits"] for k in keys)
        assert all(len(r["states"][k]["pairs"])==10 for k in keys)
        failed=[i for i,k in enumerate(keys) if any(p["status"]!="positive_gap" for p in r["states"][k]["pairs"])]
        assert cand["failed_indices"]==failed and cand["passes"]==(not failed)


def test_midpoint_pair_independent_geometry():
    r=json.loads(ARCHIVE.read_bytes())
    s=r["states"][r["candidates"][0]["states"][8]]
    stock=study.prior.prior.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    full=stock.geometry.contacts(arm,s["q_rad"],stock.geometry.cad.require_kernel())
    assert [{k:v for k,v in p.items() if k!="adjacent"} for p in full if not p["adjacent"]]==s["pairs"]
