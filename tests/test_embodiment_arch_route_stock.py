import copy
import json

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_route_stock as screen


def sources():
    fixed = screen.local.base.fixed
    report = json.loads((fixed.bc.ROOT / "embodiment-arch-route-stock-v1.json").read_text())
    return report, fixed.load(*screen.SOURCE)


def test_full_trace_all_nonadjacent_pairs_and_state_carry():
    report, src = sources()
    names = [j.child for j in screen.local.base.fixed.bc.build_arm().ordered_joints()]
    pairs = {(a,b) for i,a in enumerate(names) for b in names[i+2:]}
    assert len(pairs) == 10
    assert len(report["routes"]) == len(src["rows"]) == 8
    for route, row in zip(report["routes"], src["rows"], strict=True):
        assert route["waypoint_status"] == [s["status"] for s in row["sites"]]
        for handle, (i,j,q,_) in zip(route["states"], screen.sampled_states(row), strict=True):
            pose = report["poses"][handle["pose_id"]]
            assert (i,j,q,row["design_sha256"]) == (handle["site"], handle["update"],pose["q_rad"],pose["design_sha256"])
            assert {tuple(p["pair"]) for p in pose["pairs"]} == pairs
    broken = copy.deepcopy(src["rows"][0])
    broken["sites"][1]["seed_rad"] = [0.]*6
    with pytest.raises(ValueError, match="Discontinuous"):
        list(screen.sampled_states(broken))


def test_reconstruct_extreme_overlap():
    report, src = sources()
    pose, pair = max(((p, s) for p in report["poses"].values() for s in p["pairs"]),
                     key=lambda item:item[1]["common_volume_mm3"])
    assert pair["status"] == "positive_material_overlap"
    row = next(r for r in src["rows"] if r["design_sha256"] == pose["design_sha256"])
    bc = screen.local.base.fixed.bc
    arm = bc._changed_forearm_length(bc.build_arm(),row["forearm_change_m"])
    arm.tool_offset_m += src["extension_local_x_m"]
    frames = forward_kinematics(arm,pose["q_rad"]).link_transforms
    kernel = screen.cad.require_kernel()
    solids = []
    for name in pair["pair"]:
        link = arm.link(name)
        s = link.genome.section
        raw = screen.cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,
                                     kernel,link_frame=True)
        solids.append(screen.cad._place(raw,frames[name],kernel))
    assert {"pair":pair["pair"],**screen.cad.measure(*solids)} == pair
