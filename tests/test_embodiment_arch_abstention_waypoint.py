import json
from pathlib import Path

from projects.manipulator import embodiment_arch_abstention_waypoint as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-waypoint-v1.json"


def test_control_roster_and_endpoints():
    d = json.loads(ARCHIVE.read_bytes())
    parent = study.mapping.grid.fixed.load(study.SOURCE,study.SHA)
    ctrl, = [c for c in parent["cases"] if c["name"]==d["name"] and c["design_sha256"]==d["design_sha256"]]
    assert d["straight_control"]["levels"]==ctrl["levels"]
    assert d["straight_control"]["levels"][-1]["nonadjacent"]["nonpositive_sample_indices"]==[19,20]
    assert len(d["candidates"])==4 and d["gate"]=="abstained"
    for c in d["candidates"]:
        a,b = c["legs"]
        assert a[0]==ctrl["samples"][0] and b[-1]==ctrl["samples"][-1]
        assert a[-1]["pairs"]==b[0]["pairs"] and a[-1]["q_sha256"]==b[0]["q_sha256"]==c["via_sha256"]


def test_levels_use_all_nonadjacent_pairs():
    d = json.loads(ARCHIVE.read_bytes())
    for c in d["candidates"]:
        for level in c["levels"]:
            n = level["points_per_leg"]
            selected = [s for leg in c["legs"] for s in leg[::64//(n-1)]]
            nonadjacent = [p for s in selected for p in s["pairs"] if not p["adjacent"]]
            assert len(nonadjacent)==20*n
            assert level["passes"]==all(p["status"]=="positive_gap" for p in nonadjacent)
        assert (c["status"]=="sampled_positive_gaps")==c["levels"][-1]["passes"]


def test_direct_via_geometry():
    d = json.loads(ARCHIVE.read_bytes())
    grid = study.mapping.grid
    arm = grid.fixed.bc._changed_forearm_length(grid.fixed.bc.build_arm(),d["forearm_change_m"])
    arm.tool_offset_m+=grid.fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m=d["height_mm"]/1000
    kernel=grid.base.stock.cad.require_kernel()
    for c in d["candidates"]:
        via = [(x+y)/2 for x,y in zip(d["start_q_rad"],d["end_q_rad"],strict=True)]
        j = next(i for i,v in enumerate(arm.actuated_joints()) if v.name==c["changed_joint"])
        via[j] += c["offset_rad"]
        assert via==c["via_rad"] and arm.within_limits(via,tol=0.)
        assert grid.approach.contacts(arm,via,kernel)==c["legs"][0][-1]["pairs"]
