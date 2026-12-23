"""Exact stock geometry on a finite joint-linear interpolation of the carried arch traces."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_height_all_pairs as prior

ALL_PAIRS = ("embodiment-arch-height-all-pairs-v1.json",
             "a22680f0217daf870e4def260b335de483416b87491f5df935de374a585b6f93")
FRACTIONS = (.25,.5,.75)


def measure(arm, solids, q, kernel):
    cad = prior.height.baseline.cad
    fk = forward_kinematics(arm,q)
    placed = {n:cad._place(s,fk.link_transforms[n],kernel) for n,s in solids.items()}
    names = list(placed)
    return [dict(pair=[a,b], **cad.measure(placed[a],placed[b]))
            for i,a in enumerate(names) for b in names[i+2:]]


def study():
    stock = prior.height.baseline
    fixed = stock.local.base.fixed
    controls = fixed.load(*ALL_PAIRS)
    baseline = fixed.load(*prior.height.SOURCE)
    motion = fixed.load(*stock.SOURCE)
    kernel = stock.cad.require_kernel()
    if kernel.name != "build123d":
        raise ValueError("Requires OpenCascade geometry")
    interiors = {}
    checked = set()
    traces = []
    for route, raw in zip(baseline["routes"],motion["rows"],strict=True):
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),raw["forearm_change_m"])
        arm.tool_offset_m += motion["extension_local_x_m"]
        original = fixed.bc._digest(arm.model_dump(mode="json"))
        if original != route["design_sha256"] or raw["pair_id"] != route["pair_id"] or raw["mode"] != route["mode"]:
            raise ValueError("Route identity differs")
        arm.link("base_column").genome.section.outer_height_m = controls["candidate_height_mm"]/1000
        design = fixed.bc._digest(arm.model_dump(mode="json"))
        if design != controls["design_sha256_by_parent"][original]:
            raise ValueError("Candidate design differs")
        solids = {}
        for j in arm.ordered_joints():
            link = arm.link(j.child)
            s = link.genome.section
            solids[j.child] = stock.cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                                    s.wall_thickness_m,kernel,link_frame=True)
        segments = []
        before = None
        for handle, (site, update, q, _) in zip(route["states"],stock.sampled_states(raw),strict=True):
            key = fixed.bc._digest([original,q])
            if (key,site,update) != (handle["pose_id"],handle["site"],handle["update"]):
                raise ValueError("Archived trajectory differs")
            if key not in checked:
                result = measure(arm,solids,q,kernel)
                if result != [dict(pair=p["pair"],**p["candidate"]) for p in controls["poses"][key]]:
                    raise ValueError("Candidate endpoint parity failed")
                checked.add(key)
            if before is not None:
                start_id, start = before
                points = []
                for f in FRACTIONS:
                    mid = ((1.-f)*np.asarray(start)+f*np.asarray(q)).tolist()
                    mid_id = fixed.bc._digest([design,mid])
                    if mid_id not in interiors:
                        interiors[mid_id] = dict(design_sha256=design,q_rad=mid,pairs=measure(arm,solids,mid,kernel))
                    points.append(mid_id)
                segments.append(dict(start=start_id,end=key,site=site,update=update,interior=points))
            before = key,q
        traces.append(dict(pair_id=route["pair_id"],mode=route["mode"],design_sha256=design,segments=segments))
    if checked != controls["poses"].keys():
        raise ValueError("Incomplete endpoint control coverage")
    return dict(schema="daedalus.arch_stock_interiors.v1",sources=dict([ALL_PAIRS,prior.height.SOURCE,stock.SOURCE]),
                candidate_height_mm=controls["candidate_height_mm"],fractions=list(FRACTIONS),
                checked_endpoint_count=len(checked),interiors=interiors,routes=traces,
                scope="Quarter points of coordinatewise linear joint interpolation, with no wrapping or timing. "
                      "All ten nonadjacent link blanks. Sampled evidence only; actual motion, swept clearance, "
                      "adjacent links, joints, tool, mounts and fixtures unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
