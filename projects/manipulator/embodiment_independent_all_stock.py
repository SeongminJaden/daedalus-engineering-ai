"""Exact B-rep endpoint screen for every nonadjacent pair at two base-stock heights."""
import json

from core.assembly import forward_kinematics
from . import embodiment_independent_base_height as height_study

HEIGHT_FILE = ("embodiment-independent-base-height-v1.json","7a7b0c03a9206354d4e8a52d89cbaa3981f532541923eb7c81cd70877fa8ed51")
cad = height_study.cad


def study():
    load = cad.previous.route.design.prior.load
    bc = cad.previous.route.design.prior.clone.bc
    heights = load(*HEIGHT_FILE)
    contact = load(*height_study.SOURCE)
    if heights["source_sha256"] != height_study.SOURCE[1] or heights["ordered_route_sha256"] != contact["ordered_route_sha256"]:
        raise ValueError("Source route mismatch")
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    cases = []
    for old in contact["cases"]:
        arms = {}
        for height in (90,150):
            arm = bc._changed_forearm_length(bc.build_arm(),old["forearm_change_m"])
            arm.link("base_column").genome.section.outer_height_m = height/1000
            ref, = [c for trial in heights["trials"] if trial["base_outer_height_mm"]==height for c in trial["cases"]
                    if c["forearm_change_m"]==old["forearm_change_m"]]
            if bc._digest(arm.model_dump(mode="json"))!=ref["design_sha256"] or ref["parent_design_sha256"]!=old["design_sha256"]:
                raise ValueError("Stock design identity mismatch")
            names = [j.child for j in arm.ordered_joints()]
            solids = {}
            for n in names:
                link = arm.link(n)
                sec = link.genome.section
                solids[n] = cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                            kernel,link_frame=True)
            arms[height] = arm,ref,solids
        rows = []
        for i,pose in enumerate(old["endpoints"]):
            results = {}
            for height,(arm,ref,solids) in arms.items():
                q = pose["q_rad"]
                parent = ref["endpoints"][i]
                if parent["q_sha256"] != bc._digest(q) or parent["endpoint"] != pose["endpoint"]:
                    raise ValueError("Endpoint pose mismatch")
                frames = forward_kinematics(arm,q).link_transforms
                placed = {n:cad._place(s,frames[n],kernel) for n,s in solids.items()}
                results[height] = {(a,b):cad.measure(placed[a],placed[b])
                                   for k,a in enumerate(names) for b in names[k+2:]}
                if any(parent[k]!=v for k,v in results[height][cad.PAIR].items()):
                    raise ValueError("Known base/forearm witness mismatch")
            for pair,baseline in results[90].items():
                candidate = results[150][pair]
                if "base_column" not in pair and baseline != candidate:
                    raise ValueError("Unchanged stock pair differs across base heights")
                rows.append(dict(endpoint=pose["endpoint"],q_sha256=bc._digest(q),pair=list(pair),
                                 baseline=baseline,candidate=candidate,
                                 newly_intersecting=candidate["status"]=="positive_material_overlap" and
                                 baseline["status"]!="positive_material_overlap"))
        cases.append(dict(forearm_change_m=old["forearm_change_m"],baseline_design_sha256=arms[90][1]["design_sha256"],
                          candidate_design_sha256=arms[150][1]["design_sha256"],rows=rows,
                          candidate_endpoint_screen_pass=all(r["candidate"]["status"]=="positive_gap" and
                          r["candidate"]["common_volume_mm3"]==0 for r in rows)))
    return dict(schema="daedalus.independent_all_stock.v1",height_study_sha256=HEIGHT_FILE[1],
                contact_source_sha256=height_study.SOURCE[1],ordered_route_sha256=heights["ordered_route_sha256"],
                route_file_sha256=heights["route_file_sha256"],baseline_height_mm=90,candidate_height_mm=150,cases=cases,
                scope="All ten nonadjacent hollow link-stock pairs at each of four distinct endpoints per arm. "
                      "Link-local +X CAD convention. Adjacent bodies, intermediate poses, fixtures, actual mounting "
                      "geometry and physical collision remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
