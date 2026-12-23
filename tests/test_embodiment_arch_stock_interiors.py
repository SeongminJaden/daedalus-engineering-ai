import json
import numpy as np

from projects.manipulator import embodiment_arch_stock_interiors as screen


def source_data():
    stock = screen.prior.height.baseline
    fixed = stock.local.base.fixed
    archive = json.loads((fixed.bc.ROOT / "embodiment-arch-stock-interiors-v1.json").read_bytes())
    return stock, fixed, archive


def test_all_quarter_points_are_inside_their_own_route_segments():
    _, fixed, data = source_data()
    base = fixed.load(*screen.prior.height.SOURCE)
    names = [j.child for j in fixed.bc.build_arm().ordered_joints()]
    pairs = {(a,b) for i,a in enumerate(names) for b in names[i+2:]}
    visited = set()
    assert len(data["routes"]) == 8 and data["checked_endpoint_count"] == 84
    for route, src in zip(data["routes"], base["routes"],strict=True):
        assert (route["pair_id"],route["mode"]) == (src["pair_id"],src["mode"])
        for seg,a,b in zip(route["segments"],src["states"][:-1],src["states"][1:],strict=True):
            assert (seg["start"],seg["end"]) == (a["pose_id"],b["pose_id"])
            left, right = (np.asarray(base["poses"][k]["q_rad"]) for k in (seg["start"],seg["end"]))
            for frac,key in zip((.25,.5,.75),seg["interior"],strict=True):
                row = data["interiors"][key]
                np.testing.assert_allclose(row["q_rad"],left+frac*(right-left),rtol=0,atol=5e-16)
                assert fixed.bc._digest([route["design_sha256"],row["q_rad"]]) == key
                assert {tuple(p["pair"]) for p in row["pairs"]} == pairs
                visited.add(key)
    assert visited == data["interiors"].keys()


def test_independent_reconstruction_of_most_severe_interior_result():
    stock, fixed, data = source_data()
    row, pair = max(((r,p) for r in data["interiors"].values() for p in r["pairs"]),
                    key=lambda x:(x[1]["common_volume_mm3"],-x[1]["distance_mm"]))
    route = next(r for r in data["routes"] if r["design_sha256"]==row["design_sha256"])
    motion = fixed.load(*stock.SOURCE)
    raw = next(r for r in motion["rows"] if r["pair_id"]==route["pair_id"])
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),raw["forearm_change_m"])
    arm.tool_offset_m += motion["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = data["candidate_height_mm"]/1000
    from core.assembly import forward_kinematics
    fk = forward_kinematics(arm,row["q_rad"])
    kernel = stock.cad.require_kernel()
    solids = []
    for name in pair["pair"]:
        link = arm.link(name)
        sec = link.genome.section
        blank = stock.cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                      kernel,link_frame=True)
        solids.append(stock.cad._place(blank,fk.link_transforms[name],kernel))
    assert pair == dict(pair=pair["pair"], **stock.cad.measure(*solids))
