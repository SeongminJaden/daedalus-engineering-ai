"""Sample candidate tube envelopes on all four archived detours including endpoints."""
from collections import Counter
import json

import numpy as np
from . import embodiment_behavior_clone_detour_section_grid as grid
from . import embodiment_behavior_clone_fixed_clearance as clearance

SOURCE=("embodiment-behavior-clone-detour-section-grid-v1.json",
        "83a4eecfb455e556186c307902b7bbabfbdd021ee5b43a9799da4439ed9f6b38")
fb=grid.beam.fb


def paths():
    data={s:fb.dynamics.load(*src)["cases"] for s,src in grid.prior.SOURCES.items()}
    result={}
    for wall in ("2mm","3mm"):
        for key in ("225","275"):
            poses=[]
            for s,src in data.items():
                case=src[wall][key]
                qs=(case["motion"]["motion"]["control_tick_q_rad"] if s in ("outbound","inbound")
                    else [p["q_rad"] for p in case["hold"]["poses"]])
                if poses and poses[-1]!=qs[0]:
                    raise ValueError("Discontinuous archived path")
                poses.extend(qs[1:] if poses else qs)
            if len(poses)!=round(data["destination"][wall][key]["completed_time_s"]*48)+1:
                raise ValueError("Incomplete pose history")
            result[wall+"_"+key]=poses
    return result


def check(arm,qs,stand):
    names=[j.child for j in arm.ordered_joints()]
    i=names.index("forearm")
    minima={}
    counts={}
    for tick,q in enumerate(qs):
        vals=clearance.margins(arm,q,names,stand)
        stock,_=clearance.support.prev.boxes(arm,q,names)
        for side,other in (("elbow_interface",names[i-1]),("wrist_interface",names[i+1])):
            sat=clearance.support.prev.box_projection_margin(*stock["forearm"],*stock[other])
            vals[side,other,"forearm"]=(sat["projection_margin_m"]-sat["roundoff_guard_m"],sat["status"])
        for (category,a,b),(margin,status) in vals.items():
            counts.setdefault(category,Counter())[status]+=1
            if category not in minima or margin<minima[category]["margin_m"]:
                minima[category]=dict(margin_m=float(margin),tick=tick,pair=[a,b],status=status)
    return dict(samples=len(qs),minima=minima,status_counts=counts,
                sampled_nonmount_pass=all(set(counts[k])=={"separated"} for k in ("nonadjacent","stand","ground")))


def study():
    source=fb.dynamics.load(*SOURCE)
    _,_,design,_,_,original,_=grid.beam.replay.access.loaded.model.source.matched.inputs()
    start=design["policies"]["learned"]["knots"][0]["q_rad"]
    names=[j.child for j in original.ordered_joints()]
    _,(c,axes,half)=clearance.support.prev.boxes(original,start,names)
    h=clearance.support.LIFT_M/2
    stand=(c-axes[:,1]*(half[1]+h),axes,np.array([half[0],h,half[2]]))
    histories=paths()
    rows=[]
    for candidate in source["candidates"]:
        if candidate["failed"]:
            continue
        dims=candidate["dimensions_mm"]
        arm=grid.beam.replay.structural.beam.section_arm(original,dims)
        if fb.bc._digest(arm.model_dump(mode="json"))!=candidate["design_sha256"]:
            raise ValueError("Candidate identity mismatch")
        rows.append(dict(dimensions_mm=dims,design_sha256=candidate["design_sha256"],
                         cases={name:check(arm,qs,stand) for name,qs in histories.items()}))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_section_clearance.v1",candidate_source_sha256=SOURCE[1],
        path_sources={s:v[1] for s,v in grid.prior.SOURCES.items()},pose_sha256={n:fb.bc._digest(q) for n,q in histories.items()},
        sample_hz=48,original_outer_width_height_mm=[50,70],
        original_outer_box={n:check(original,qs,stand) for n,qs in histories.items()},candidates=rows,scope="Original historical poses applied to candidate geometry. Full-length outer boxes "
        "and aligned raised pedestal. Fixed stand mount excluded. Adjacent elbow and wrist areas reported separately: "
        "overlap of stock envelopes can require a joint cutout; contact is not evidence of a verified physical fit. "
        "Guarded positive separating-axis projection bounds sampled separation. Negative values are signed projection "
        "margins, not machined interference measurements. No continuous sweep, cables, motors, cutouts, mounts, payload solid, "
        "manufacturing tolerance or redesigned dynamics."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
