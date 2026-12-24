"""Two previously modeled base-column outer section heights on fixed handoff configurations.

Only the transverse height changes; both outer faces and the hollow interior
move. All pairs involving this stock are recomputed. The remaining archived
measurements carry forward after checking FK and body identity. The sample
screen omits mounts, ground and intersample motion. No dynamics are replayed.
"""
import json

import numpy as np
from . import embodiment_demo_handoff_stock_choice as source
from . import embodiment_arch_base_hold_torque as gravity

SOURCE = ("embodiment-demo-handoff-stock-choice-v1.json",
          "d416b454b6d36accb75f04f27cf8d99bcea4da882b6e1d78a6f55f1c18660a7a")
HEIGHT = ("embodiment-arch-route-stock-height-v1.json",
          "fb86b3abd277fb7d023f28722fe413ef4e6e5c9b438acd6911de94c1ae90391c")


def study():
    prior = source.choice.prior
    sim = prior.sim
    old = prior.load(*SOURCE)
    tracking = prior.load(*source.SOURCE)
    heights = prior.load(*HEIGHT)
    cost = prior.load(*gravity.COST)
    if 150. not in heights["coarse_grid_mm"] or [c["height_mm"] for c in cost["cases"]]!=[90.,171.5625]:
        raise ValueError("Lost registered geometric controls")
    kernel = source.stock.cad.require_kernel()
    density = tracking["density_kg_m3"]
    trials = []
    for height in (90.,150.,171.5625):
        designs, poses, qualified = [], {}, []
        for result, parent in zip(old["candidates"],tracking["candidates"],strict=True):
            stock = sim._changed_forearm_length(sim.build_arm(), result["change_m"])
            original = sim._digest(stock.model_dump(mode="json"))
            if original!=result["design_sha256"] or original!=parent["design_sha256"]:
                raise ValueError("Unmatched nominal design")
            arm = stock.model_copy(deep=True)
            base = arm.link("base_column")
            if base.genome.section.outer_height_m!=.09:
                raise ValueError("Unexpected base height")
            base.genome.section.outer_height_m = height/1000
            design = sim._digest(arm.model_dump(mode="json"))
            solids = {}
            if height!=90.:
                for link in arm.links:
                    if link.name!=base.name and link!=stock.link(link.name):
                        raise ValueError("Non-base stock changed")
                    s = link.genome.section
                    solids[link.name] = source.stock.cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                                                     s.wall_thickness_m,kernel,link_frame=True)
            branches = {}
            for name, branch in result["branches"].items():
                failed, gaps, adjacent = [], [], []
                for row in branch["samples"]:
                    key = row["pose_id"]
                    ref = old["poses"][key]
                    q = ref["q_rad"]
                    if sim._digest([original,q])!=key:
                        raise ValueError("Source pose identity mismatch")
                    if key not in poses:
                        fk = sim.forward_kinematics(arm,q)
                        original_fk = sim.forward_kinematics(stock,q)
                        if any(not np.array_equal(t, original_fk.link_transforms[n]) for n,t in fk.link_transforms.items()):
                            raise ValueError("Section change moved a body frame")
                        delta = sim.joint_torques(arm,q,density)-sim.joint_torques(stock,q,density)
                        pairs = []
                        for p in ref["pairs"]:
                            if height==90. or base.name not in p["pair"]:
                                pairs.append(p)
                            else:
                                placed = [source.stock.cad._place(solids[n],fk.link_transforms[n],kernel) for n in p["pair"]]
                                pairs.append(dict(pair=p["pair"],adjacent=p["adjacent"],**source.stock.cad.measure(*placed)))
                        poses[key] = dict(design_sha256=design,pairs=pairs,holding_delta_nm=delta.tolist())
                    pairs = poses[key]["pairs"]
                    nonadjacent = [p for p in pairs if not p["adjacent"]]
                    gaps.extend(p["distance_mm"] for p in nonadjacent)
                    adjacent.extend(p["status"] for p in pairs if p["adjacent"])
                    if any(p["status"]!="positive_gap" for p in nonadjacent):
                        failed.append(row["tick"])
                branches[name] = dict(failed_ticks=failed,min_nonadjacent_gap_mm=min(gaps),
                                      adjacent_overlap_count=adjacent.count("positive_material_overlap"),
                                      adjacent_unresolved_count=adjacent.count("touch_or_unresolved"))
            passed = all(not b["failed_ticks"] for b in branches.values())
            if passed:
                qualified.append(parent)
            designs.append(dict(change_m=result["change_m"],source_design_sha256=original,design_sha256=design,
                                base_mass_kg=base.mass_kg(density),sampled_pass=passed,branches=branches))
        trials.append(dict(height_mm=height,poses=poses,designs=designs,
                           registered_choice=source.choice.choose(qualified,tracking["registered"]["cap_m"])))
    return dict(schema="daedalus.demo_handoff_base_repair.v1",scope=__doc__,trials=trials,
                sources={**old["sources"],**dict([SOURCE,HEIGHT,gravity.COST])},density_kg_m3=density,
                **{k:old[k] for k in ("split","demo_id","trajectory_group_id","initial_q_rad")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
