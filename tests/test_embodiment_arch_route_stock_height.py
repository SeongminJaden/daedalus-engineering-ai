import json

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_route_stock_height as screen


def saved():
    return json.loads((screen.baseline.local.base.fixed.bc.ROOT / "embodiment-arch-route-stock-height-v1.json").read_text())


def test_all_states_and_endpoints_and_bracket():
    data = saved()
    old = screen.baseline.local.base.fixed.load(*screen.SOURCE)
    assert len(data["endpoints"]) == 32
    assert len(old["poses"]) == 84
    by_height = {t["height_mm"]:t for t in data["trials"]}
    for t in data["trials"]:
        assert set(t["poses"]) == set(old["poses"])
        assert t["all_sampled_clear"] == all(s["status"]=="positive_gap" for s in t["poses"].values())
        assert t["all_endpoints_clear"] == all(t["poses"][e["pose_id"]]["status"]=="positive_gap" for e in data["endpoints"])
    for key, pose in old["poses"].items():
        reference, = (p for p in pose["pairs"] if p["pair"]==data["pair"])
        assert {**by_height[90]["poses"][key], "pair":data["pair"]} == reference
    for b in data["brackets"]:
        assert not by_height[b["failing_mm"]]["all_sampled_clear"]
        assert by_height[b["passing_mm"]]["all_sampled_clear"]
        assert abs(b["passing_mm"]-b["failing_mm"]) == 30/64


def test_limiting_gap_on_nearest_tested_pass():
    data = saved()
    fixed = screen.baseline.local.base.fixed
    old = fixed.load(*screen.SOURCE)
    route = fixed.load(*screen.baseline.SOURCE)
    passing = min((t for t in data["trials"] if t["all_sampled_clear"]),key=lambda t:abs(t["height_mm"]-90))
    pose_id = min(passing["poses"],key=lambda k:passing["poses"][k]["distance_mm"])
    state = old["poses"][pose_id]
    row = next(r for r in route["rows"] if r["design_sha256"] == state["design_sha256"])
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = passing["height_mm"]/1000
    assert fixed.bc._digest(arm.model_dump(mode="json")) == passing["design_sha256_by_parent"][state["design_sha256"]]
    kernel = screen.baseline.cad.require_kernel()
    frames = forward_kinematics(arm,state["q_rad"]).link_transforms
    solids = []
    for name in data["pair"]:
        link = arm.link(name)
        s = link.genome.section
        raw = screen.baseline.cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                               s.wall_thickness_m,kernel,link_frame=True)
        solids.append(screen.baseline.cad._place(raw,frames[name],kernel))
    assert screen.baseline.cad.measure(*solids) == passing["poses"][pose_id]
