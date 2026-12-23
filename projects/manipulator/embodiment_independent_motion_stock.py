"""Finite joint-linear route sampling with hollow-stock B-reps at the selected base height."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_base_height_bracket as bracket

SOURCE = ("embodiment-base-height-bracket-v1.json","9b2140d767f8daf9580310ba4db40025e8370bc27a0919716107459fb6f7de30")
HEIGHT_MM = 144.140625
DIVISIONS = 4


def study():
    cad = bracket.cad
    bc = cad.previous.route.design.prior.clone.bc
    load = cad.previous.route.design.prior.load
    selection = load(*SOURCE)
    route = load(*cad.previous.SOURCE)
    if (selection["route_sha256"] != route["ordered_route_sha256"] or
            selection["bracket"]["observed_pass_mm"] != HEIGHT_MM):
        raise ValueError("Selected route or height changed")
    selected, = [r for r in selection["trials"] if r["height_mm"] == HEIGHT_MM]
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    cases = []
    endpoints = []
    for c in route["cases"]:
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != c["design_sha256"]:
            raise ValueError("Parent arm mismatch")
        arm.link("base_column").genome.section.outer_height_m = HEIGHT_MM/1000
        design = bc._digest(arm.model_dump(mode="json"))
        names = [j.child for j in arm.ordered_joints()]
        solids = {}
        for n in names:
            link = arm.link(n)
            sec = link.genome.section
            solids[n] = cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,
                                        sec.wall_thickness_m,kernel,link_frame=True)
        poses = []
        q0 = c["route_start_q_rad"]
        for i,row in enumerate(c["rows"]):
            if row["status"] != "accepted" or q0 != row["sequential"]["seed_q_rad"]:
                raise ValueError("Unaccepted or discontinuous pinned route")
            q1 = row["sequential"]["proposed_q_rad"]
            for j in range(0 if i==0 else 1, DIVISIONS+1):
                f = j/DIVISIONS
                q = q1 if j==DIVISIONS else q0 if j==0 else ((1-f)*np.array(q0)+f*np.array(q1)).tolist()
                frames = forward_kinematics(arm,q).link_transforms
                placed = {n:cad._place(s,frames[n],kernel) for n,s in solids.items()}
                checks = []
                for k,a in enumerate(names):
                    for b in names[k+2:]:
                        measured = cad.measure(placed[a],placed[b])
                        ok = (measured["status"]=="positive_gap" and measured["common_volume_mm3"]==0
                              and measured["distance_mm"]>=selection["required_mm"])
                        checks.append(dict(pair=[a,b],passes=ok,**measured))
                endpoint = j in (0,DIVISIONS)
                label = ("route_start" if j==0 else row["target_id"]) if endpoint else None
                sample = dict(segment=i+1,fraction=f,endpoint=label,q_rad=q,q_sha256=bc._digest(q),pairs=checks)
                poses.append(sample)
                if endpoint:
                    endpoints.extend(dict(design_sha256=design,q_sha256=sample["q_sha256"],endpoint=label,**p) for p in checks)
            q0 = q1
        cases.append(dict(design_sha256=design,parent_design_sha256=c["design_sha256"],
                          forearm_change_m=c["forearm_change_m"],samples=poses))
    minimum = min(endpoints,key=lambda r:r["distance_mm"])
    if (len(endpoints)!=selected["checked"] or sum(r["passes"] for r in endpoints)!=selected["passed"] or
            minimum!=selected["minimum"]):
        raise ValueError("Endpoint verdicts or limiting CAD witness differ")
    return dict(schema="daedalus.independent_motion_stock.v1",selection_sha256=SOURCE[1],route_file_sha256=cad.previous.SOURCE[1],
                route_sha256=route["ordered_route_sha256"],height_mm=HEIGHT_MM,required_mm=selection["required_mm"],
                equal_subdivisions_per_segment=DIVISIONS,cases=cases,
                scope="Finite joint-linear interpolants of frozen unwrapped knots. Nonadjacent hollow stock at "
                      "sampled poses only. Between-sample clearance, adjacent bodies, tracking and mounts unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
