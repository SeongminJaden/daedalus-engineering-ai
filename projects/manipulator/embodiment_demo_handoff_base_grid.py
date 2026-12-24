"""Minimum base stock mass among a finite grid with positive sampled nonadjacent gaps.

Five widths come from actual link blanks on the same short arm; only 90 mm
was previously used for the base. Heights are the three prior handoff base
trials. No width is a manufacturing or mounting constraint. The inner cavity
changes with both outer dimensions at fixed wall. All original branches and
15 pairs remain addressable by their pose IDs. No swept or hardware claim.
"""
import json

import numpy as np

from . import embodiment_demo_handoff_base_repair as repair

SOURCE = ("embodiment-demo-handoff-base-repair-v1.json",
          "2f0504d2fd424c8dbd136f4d0f92fe71ea539c07f7cfee31d3a4f65146ed0e97")


def study():
    prior = repair.source.choice.prior
    sim = prior.sim
    cad = repair.source.stock.cad
    parent = prior.load(*SOURCE)
    old = prior.load(*repair.SOURCE)
    short, = [c for c in old["candidates"] if c["change_m"]==-.02]
    stock = sim._changed_forearm_length(sim.build_arm(),-.02)
    original = sim._digest(stock.model_dump(mode="json"))
    if original!=short["design_sha256"] or parent["trajectory_group_id"]!=old["trajectory_group_id"]:
        raise ValueError("Different short design or source task")
    widths = sorted({1000*l.genome.section.outer_width_m for l in stock.links})
    heights = [t["height_mm"] for t in parent["trials"]]
    if widths!=[40,45,50,60,90] or heights!=[90,150,171.5625]:
        raise ValueError("Grid source changed")
    kernel = cad.require_kernel()
    branches = {k:b["samples"] for k,b in short["branches"].items()}
    keys = sorted({r["pose_id"] for b in branches.values() for r in b})
    configs = {k:old["poses"][k]["q_rad"] for k in keys}
    frames = {k:sim.forward_kinematics(stock,q).link_transforms for k,q in configs.items()}
    placed = {k:{} for k in keys}
    for link in stock.links:
        if link.name=="base_column":
            continue
        s = link.genome.section
        blank = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
        for k in keys:
            placed[k][link.name] = cad._place(blank,frames[k][link.name],kernel)
    cases = []
    for w in widths:
        for h,reference in zip(heights,parent["trials"],strict=True):
            arm = stock.model_copy(deep=True)
            base = arm.link("base_column")
            s = base.genome.section
            s.outer_width_m,s.outer_height_m=w/1000,h/1000
            design = sim._digest(arm.model_dump(mode="json"))
            blank = cad.build_solid(base.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,
                                    kernel,link_frame=True)
            poses = {}
            for k,q in configs.items():
                if sim._digest([original,q])!=k:
                    raise ValueError("Archived pose mismatch")
                fk = sim.forward_kinematics(arm,q)
                if any(not np.array_equal(fk.link_transforms[n],f) for n,f in frames[k].items()):
                    raise ValueError("Section modification moved a link")
                old_pairs = reference["poses"][k]["pairs"]
                if w==90.:
                    if reference["poses"][k]["design_sha256"]!=design:
                        raise ValueError("Prior control design mismatch")
                    poses[k]=old_pairs
                    continue
                body = cad._place(blank,fk.link_transforms[base.name],kernel)
                pairs = []
                for p in old_pairs:
                    if base.name in p["pair"]:
                        a,b = [body if n==base.name else placed[k][n] for n in p["pair"]]
                        p = dict(pair=p["pair"],adjacent=p["adjacent"],**cad.measure(a,b))
                    pairs.append(p)
                poses[k] = pairs
            failed = {name:[r["tick"] for r in rows if any(p["status"]!="positive_gap" for p in poses[r["pose_id"]]
                                                             if not p["adjacent"])] for name,rows in branches.items()}
            cases.append(dict(width_mm=w,height_mm=h,wall_mm=1000*s.wall_thickness_m,design_sha256=design,
                              mass_kg=base.mass_kg(parent["density_kg_m3"]),poses=poses,failed_ticks=failed,
                              passes=not any(failed.values()), minimum_gap_mm=min(
                                  p["distance_mm"] for pairs in poses.values() for p in pairs if not p["adjacent"])))
    minimum = min((c["mass_kg"] for c in cases if c["passes"]),default=None)
    return dict(schema="daedalus.demo_handoff_base_grid.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**parent["sources"]},
                width_sources_mm={l.name:l.genome.section.outer_width_m*1000 for l in stock.links},
                branches={n:[dict(tick=r["tick"],pose_id=r["pose_id"]) for r in rows] for n,rows in branches.items()},
                configs=configs,source_design_sha256=original,cases=cases,minimum_passing_mass_kg=minimum,
                lightest_sections_mm=[[c["width_mm"],c["height_mm"]] for c in cases if c["passes"] and c["mass_kg"]==minimum],
                **{k:parent[k] for k in ("density_kg_m3","split","demo_id","trajectory_group_id","initial_q_rad")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
