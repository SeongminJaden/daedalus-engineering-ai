"""Sampled separating-axis test for specified rectangular link envelopes."""
import math

import numpy as np

from core.assembly import forward_kinematics
from .endpoint_floor_ik import joint_segment_samples


def box_projection_margin(center_a,axes_a,half_a,center_b,axes_b,half_b):
    """Largest signed projection gap over face normals and edge cross products."""
    delta = center_b-center_a
    crossed = np.cross(axes_a.T[:,None,:],axes_b.T[None,:,:]).reshape(9,3)
    lengths = np.linalg.norm(crossed,axis=1)
    stable = lengths > math.sqrt(np.finfo(float).eps)
    directions = np.vstack((axes_a.T,axes_b.T,crossed[stable]/lengths[stable,None]))
    radii = np.abs(directions@axes_a)@half_a + np.abs(directions@axes_b)@half_b
    gaps = np.abs(directions@delta)-radii
    i = int(np.argmax(gaps))
    gap = float(gaps[i])
    guard = 128*math.ulp(1.)*(1+np.linalg.norm(center_a)+np.linalg.norm(center_b)+np.sum(half_a)+np.sum(half_b))
    if gap>guard:
        status = "separated"
    elif gap < -guard and not np.any((lengths>0)&~stable):
        status = "envelope_overlap"
    else:
        status = "contact_or_unresolved"
    return dict(status=status,projection_margin_m=gap,axis_world=directions[i].tolist(),roundoff_guard_m=float(guard))


def sampled_self_interference(arm,layout,segments,pairs):
    halves = {}
    for name in {n for pair in pairs for n in pair}:
        link = arm.link(name)
        section = link.genome.section
        halves[name] = np.array((link.length_m,section.outer_height_m,section.outer_width_m))/2
    accepted = set(layout["accepted_poses"])
    poses = layout["endpoint_ik"]["poses"]
    minima,failures,missing = {},{},[]
    for start,end,intervals in segments:
        unavailable = [p for p in (start,end) if p not in accepted]
        if unavailable:
            missing.append(dict(start=start,end=end,unavailable_poses=unavailable))
            continue
        a,b = (np.asarray(poses[p]["solution_angles_rad"]) for p in (start,end))
        for index,fraction,q in joint_segment_samples(a,b,intervals):
            pose = forward_kinematics(arm,q)
            boxes = {}
            for name,half in halves.items():
                frame = pose.link_transforms[name]
                center = frame[:3,3]+frame[:3,0]*half[0]
                boxes[name] = (center,frame[:3,:3],half)
            for left,right in pairs:
                r = box_projection_margin(*boxes[left],*boxes[right])
                pair = (left,right)
                witness = dict(r,pair=list(pair),start=start,end=end,intervals=intervals,sample=index,
                               fraction=fraction,angles_rad=q.tolist())
                if pair not in minima or r["projection_margin_m"]<minima[pair]["projection_margin_m"]:
                    minima[pair] = witness
                if r["status"]!="separated":
                    key = r["status"]
                    if key not in failures or r["projection_margin_m"]<failures[key]["projection_margin_m"]:
                        failures[key] = witness
    status = ("envelope_overlap" if "envelope_overlap" in failures else
              "contact_or_unresolved" if failures else "unassessed" if missing else "sampled_clear")
    return dict(status=status,requested_pairs=[list(pair) for pair in pairs],minimum_by_pair=list(minima.values()),
                governing=min(minima.values(),key=lambda r:r["projection_margin_m"],default=None),
                failure_witnesses=failures,unassessed_segments=missing)
