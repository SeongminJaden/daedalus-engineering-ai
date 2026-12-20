"""Screen a tool-fixed spherical attachment envelope against five non-mounting link boxes."""
import argparse
import json
import math
import numpy as np

from . import embodiment_riser_interpolated_clearance as interpolation
from .stock_interference import _relative_radii

sampled=interpolation.sampled
PARENT="embodiment-riser-interpolated-clearance-v1.json"
PARENT_SHA="d6beb47332baaaa185a18266dcfe07c59b43e2faf7ce4d8e6fd86b89053655fd"
RADII_MM=(40.,100.,120.5,125.)
MOUNT="tool_flange"
GUARD=1e-12


def summarize(radius_m, distances, allowances):
    gaps=np.asarray(distances)-radius_m
    i=int(np.argmin(gaps))
    bounds=np.minimum(gaps[1:],gaps[:-1])-GUARD-np.asarray(allowances)
    j=int(np.argmin(bounds))
    lower=math.nextafter(float(bounds[j]),-math.inf)
    status=("sampled_overlap" if gaps[i]<-GUARD else
            "sampled_contact_within_guard" if gaps[i]<=GUARD else
            "separated_interpolation" if lower>0 else "inconclusive_interpolation")
    return dict(status=status,minimum_sampled_gap_m=float(gaps[i]),sample_tick=i,
                lowest_interval_bound_m=lower,interval_start_tick=j,interval_motion_allowance_m=allowances[j],
                overlap_samples=int(np.sum(gaps < -GUARD)),contact_samples=int(np.sum(np.abs(gaps)<=GUARD)))


def scan(arm,poses,source,radii):
    sizes=source["link_size_local_xyz_m"]
    center=np.asarray(source["payload_center_tool_m"])
    bodies={n:(n,np.array([v[0]/2,0.,0.]),np.array(v)/2) for n,v in sizes.items()}
    bodies["sphere_center"]=(None,center,np.zeros(3))
    relative=_relative_radii(arm,bodies,[(n,"sphere_center") for n in sizes])
    distances={n:[] for n in sizes}
    losses={n:[] for n in sizes}
    for tick,q in enumerate(poses):
        fk=sampled.forward_kinematics(arm,q)
        point=fk.tool[:3,3]+fk.tool[:3,:3]@center
        for n,size in sizes.items():
            distances[n].append(sampled.point_distance(point,*sampled.box(fk.link_transforms[n],size)))
            if tick:
                _,loss=interpolation.bound(0.,0.,np.subtract(q,poses[tick-1]),relative[n,"sphere_center"])
                losses[n].append(math.nextafter(loss*(1+128*math.ulp(1.)),math.inf))
    cases=[]
    for mm in radii:
        all_links={n:summarize(mm/1000,distances[n],losses[n]) for n in sizes}
        mount=all_links.pop(MOUNT)
        limiting=min(all_links,key=lambda n:all_links[n]["lowest_interval_bound_m"])
        cases.append(dict(radius_mm=mm,by_non_mounting_link=all_links,limiting_link=limiting,
                          non_mounting_all_separated=all(r["status"]=="separated_interpolation" for r in all_links.values()),
                          excluded_mount_diagnostic=mount))
    return cases


def study(radii=RADII_MM):
    if not radii or any(not math.isfinite(r) or r<=0 for r in radii) or len(radii)>32:
        raise ValueError("Specify 1 to 32 positive finite sphere radii in mm")
    fb=sampled.feedback
    parent=fb.runner.fixture.load(PARENT,PARENT_SHA)
    source=fb.runner.fixture.load(interpolation.PARENT,parent["parent_sha256"])
    expected=fb.runner.fixture.load(sampled.PARENT,source["parent_sha256"])
    poses=[]
    def capture(tick,q):
        if tick!=len(poses):
            raise ValueError("Missing tracked pose")
        poses.append(list(q))
    final=[]
    trial=fb.study(observe_pose=capture,observe_final_pose=lambda tick,q:final.append((tick,q)))
    last,=final
    capture(*last)
    if (len(poses)!=769 or fb.runner.fixture.digest(poses)!=parent["extended_pose_history_sha256"]
        or fb.runner.fixture.digest(poses[:-1])!=parent["original_pose_history_sha256"] or json.loads(json.dumps(trial))!=expected):
        raise ValueError("Frozen feedback or tracked poses differ")
    _,_,base=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    geom=fb.runner.fixture.load(fb.PARENT,trial["parent_sha256"])
    arm=fb.loads.prior.ep.peak.beam.section_arm(base,geom["section_mm"])
    return dict(schema="daedalus.riser_attachment.v1",parent_sha256=PARENT_SHA,pose_sha256=parent["extended_pose_history_sha256"],
                center_tool_m=source["payload_center_tool_m"],guard_m=GUARD,assumed_mount=MOUNT,
                interval_count=768,interval_s=1/192,cases=scan(arm,poses,source,radii),
                scope="Synthetic solid sphere rigidly attached via the terminal flange; flange contacts/overlaps reported "
                      "separately and intentionally excluded from non-mounting clearance. Sphere orientation is immaterial. "
                      "Uses point-to-solid-box distance minus radius and bounds center motion relative to each link under "
                      "direct joint-linear interpolation. No bracket, measured payload shape, fit, mass/inertia change, "
                      "environment clearance, hardware or actual intra-step dynamics assessment.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radii-mm",nargs="+",type=float,default=RADII_MM)
    print(json.dumps(study(parser.parse_args().radii_mm),indent=2,sort_keys=True,allow_nan=False))
