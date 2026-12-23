"""Recheck all nonadjacent hollow stocks on the first passing base-height candidate."""
import json
from collections import Counter

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_route_stock_height as height

HEIGHT = ("embodiment-arch-route-stock-height-v1.json",
          "fb86b3abd277fb7d023f28722fe413ef4e6e5c9b438acd6911de94c1ae90391c")


def study():
    stock = height.baseline
    fixed = stock.local.base.fixed
    original = fixed.load(*height.SOURCE)
    dimensions = fixed.load(*HEIGHT)
    routes = fixed.load(*stock.SOURCE)
    if dimensions["stock_source_sha256"] != height.SOURCE[1] or original["source_sha256"] != stock.SOURCE[1]:
        raise ValueError("Stock sources differ")
    candidate = min((t for t in dimensions["trials"] if t["all_sampled_clear"]), key=lambda t:t["height_mm"])
    kernel = stock.cad.require_kernel()
    if kernel.name != "build123d":
        raise ValueError("Requires OpenCascade stock geometry")
    designs = {}
    for row in routes["rows"]:
        identity = row["design_sha256"]
        if identity in designs:
            continue
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m += routes["extension_local_x_m"]
        if fixed.bc._digest(arm.model_dump(mode="json")) != identity:
            raise ValueError("Original design mismatch")
        variant = arm.model_copy(deep=True)
        variant.link("base_column").genome.section.outer_height_m = candidate["height_mm"]/1000
        if fixed.bc._digest(variant.model_dump(mode="json")) != candidate["design_sha256_by_parent"][identity]:
            raise ValueError("Height candidate differs")
        solids = {}
        for j in variant.ordered_joints():
            link = variant.link(j.child)
            s = link.genome.section
            solids[j.child] = stock.cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                                    s.wall_thickness_m,kernel,link_frame=True)
        designs[identity] = arm, variant, solids

    poses = {}
    counts = Counter()
    for key, archived in original["poses"].items():
        arm, variant, solids = designs[archived["design_sha256"]]
        q = archived["q_rad"]
        if fixed.bc._digest([archived["design_sha256"],q]) != key:
            raise ValueError("Pose identity differs")
        nominal, changed = (forward_kinematics(model,q) for model in (arm,variant))
        if (not np.array_equal(nominal.tool,changed.tool) or any(not np.array_equal(t,changed.link_transforms[n])
                                                                 for n,t in nominal.link_transforms.items())):
            raise ValueError("Kinematic transform differs")
        placed = {n:stock.cad._place(s,changed.link_transforms[n],kernel) for n,s in solids.items()}
        names = list(placed)
        pairs = [(a,b) for i,a in enumerate(names) for b in names[i+2:]]
        results = []
        for (a,b), old in zip(pairs,archived["pairs"],strict=True):
            if old["pair"] != [a,b]:
                raise ValueError("Baseline pair roster differs")
            measured = stock.cad.measure(placed[a],placed[b])
            reference = {k:old[k] for k in measured}
            if "base_column" not in (a,b) and measured != reference:
                raise ValueError("Unchanged stock pair differs")
            if (a,b) == height.PAIR and measured != candidate["poses"][key]:
                raise ValueError("Passing archived pair differs")
            transition = old["status"] + "_to_" + measured["status"]
            counts[transition] += 1
            results.append(dict(pair=[a,b],baseline=reference,candidate=measured))
        poses[key] = results
    return dict(schema="daedalus.arch_height_all_pairs.v1", sources=dict([HEIGHT,height.SOURCE,stock.SOURCE]),
                baseline_height_mm=90.,candidate_height_mm=candidate["height_mm"],
                design_sha256_by_parent=candidate["design_sha256_by_parent"], poses=poses,
                transition_counts=dict(counts), scope="Pose IDs resolve to exact joints and route occurrences in "
                "the source stock archive. All ten nonadjacent link-blank pairs only. Adjacent bodies, joints, "
                "mounts, tools, fixtures, deflection, manufacturing variation and swept motion are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
