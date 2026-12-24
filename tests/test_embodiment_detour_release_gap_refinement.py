import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_detour_release_gap_refinement as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-detour-release-gap-refinement-v1.json")


def test_pinned_controls_and_interpolation():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="b456a4b0cefa1e7967b95a064b1de400b70bf94a10f39acbf7b35d771e000871"
    out=json.loads(raw)
    src=json.loads(study.SOURCE_PATH.read_bytes())
    assert len(out["recorded"])==21 and len(out["interpolated"])==30
    assert out["selected_left_ticks"]==[19,18]
    for old,row in zip(src["stock"],out["recorded"],strict=True):
        assert all(row[k]==v for k,v in old.items())
    for s in out["interpolated"]:
        i=s["left_tick"]
        left,right=src["run"]["trace"][i:i+2]
        q=np.array(left["q_rad"])+(np.array(right["q_rad"])-left["q_rad"])*s["numerator"]/16
        np.testing.assert_allclose(s["q_rad"],q,rtol=0,atol=3e-16)
        assert s["task_time_s"]==2.75+(i+s["numerator"]/16)/32
        assert len({tuple(p["pair"]) for p in s["pairs"]})==10


def test_independent_interior_minimum_distance():
    out=json.loads(ARCHIVE.read_bytes())
    w=out["interior_minimum"]
    row=next(s for s in out["interpolated"] if s["state_id"]==w["state_id"])
    stock=study.release.hold.residual.previous.parent.prior.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    frames=forward_kinematics(arm,row["q_rad"]).link_transforms
    cad=stock.geometry.cad
    kernel=cad.require_kernel()
    solids=[]
    for n in w["pair"]:
        link=arm.link(n)
        sec=link.genome.section
        solid=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
        solids.append(cad._place(solid,frames[n],kernel))
    assert solids[0].distance_to(solids[1])==pytest.approx(w["distance_mm"],abs=1e-8)
    assert min(p["distance_mm"] for s in out["recorded"]+out["interpolated"] for p in s["pairs"])==out["combined_minimum"]["distance_mm"]
