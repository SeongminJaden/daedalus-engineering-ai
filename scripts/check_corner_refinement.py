"""Tighten the translate-first third leg by tiling its four underside corners."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak


def refine(near,a,b,yaw,drift=200,side=16,divisions=8,yaw_error_deg=0):
    """Bound normal reserve at 930 µm with 50 µm downward positioning error."""
    tilt = math.radians(2)
    radius = math.hypot(4000,4000)
    pad = drift+radius*(1-math.cos(tilt))+100*math.sin(tilt)
    peak = swept_peak(near,a,b,half=radius+pad)
    # Prove a small positive vertical margin by contradiction. Restrict
    # projections only for points that could violate this stronger target.
    target = .09
    if 880-100-radius*math.sin(tilt)-peak>=target:
        return dict(tile_um=side/divisions,tiles=0,margin_um=880-100-radius*math.sin(tilt)-peak)
    inner = 880-100-math.hypot(4000,4000-side)*math.sin(tilt)-peak
    # A violation requires the tilt to point nearly along the corner.
    # Bound its projected correction relative to the outer corner direction.
    required = 880-100-peak-target
    if required<=0:
        raise ValueError("Expected a positive tilt drop requirement")
    dot_min = required/math.sin(tilt)
    theta_min = math.asin(required/radius)
    max_shift = pad-drift
    depth_min = max(0,880-peak-target-radius*math.sin(tilt))
    min_shift = dot_min*(1-math.cos(theta_min))+depth_min*math.sin(theta_min)
    spread = math.sqrt(2*max(0,1-(dot_min-side*math.sqrt(2))/radius))
    slack = max_shift*spread+max_shift-min_shift
    # Yaw acts on the untilted point, before the bounded projection shift.
    yaw_pad = 2*radius*math.sin(math.radians(yaw_error_deg)/2)
    slack += yaw_pad*(1+max_shift/radius)
    size = side/divisions
    angle = math.radians(yaw)
    c,s = math.cos(angle),math.sin(angle)
    bounds = []
    for sx in (-1,1):
        for sz in (-1,1):
            for i in range(divisions):
                for j in range(divisions):
                    x = sx*(4000-i*size)
                    z = sz*(4000-j*size)
                    # Enclose the rotated tile in a world-aligned square.
                    u,v = x-sx*size/2,z-sz*size/2
                    offset = np.array([c*u-s*v,s*u+c*v])
                    direction = np.array([c*sx-s*sz,s*sx+c*sz])/math.sqrt(2)
                    offset -= direction*max_shift
                    half = drift+slack+size*(abs(c)+abs(s))/2
                    high = swept_peak(near,a+offset,b+offset,half=half)
                    margin = 880-100-math.hypot(x,z)*math.sin(tilt)-high
                    bounds.append((margin,x,z,high))
    worst,x,z,high = min(bounds)
    return dict(tile_um=size,tiles=len(bounds),interior_margin_um=inner,
                conditional_corner_margin_um=worst,limiting_outer_xz_um=[x,z],peak_um=high,
                margin_um=min(target,inner,worst),direction_slack_um=slack)


def yaw_witness(a,b,vertex,yaw):
    """Construct a diagonal tip pose and split drift equally across world axes."""
    from scripts.check_scheduled_yaw import head_frame

    theta = math.radians(2)
    angle = math.radians(yaw+135)
    u = np.array([math.cos(angle),math.sin(angle)])
    reach = (4000*math.sqrt(2)-1-(881-vertex[1])*math.sin(theta))/math.cos(theta)
    pivot = vertex[[0,2]]-reach*u
    fraction = (pivot-a).sum()/(b-a).sum()
    drift = pivot-(a+fraction*(b-a))
    normal = np.array([u[0]*math.sin(theta),math.cos(theta),u[1]*math.sin(theta)])
    if not 0<=fraction<=1 or abs(drift).max()>200:
        raise ValueError("Witness exceeds the lateral drift budget")
    return pivot,head_frame(normal,yaw),fraction,drift


def study(root,data,*,sensitivity=False):
    keys = ("yaw-circuit","recovery-routes","diagonal","site-recovery")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,paths,control,plan = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(prior["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed circuit controls")
    serial, = [r for r in plan["cases"][-1]["routes"] if not r["concurrent"]]
    yaw = (serial["stops"][1]["angle_deg"]+45)%90
    a,b = np.array(paths["paths_um"]["serial"][2:4])
    if prior["target"]!="bushing-3-4" or prior["standoff_um"]!=930 or yaw!=67.5:
        raise ValueError("Unexpected limiting leg")
    if sensitivity:
        witness = (data/"workcell-web-400-route-witness.json").read_bytes()
        hashes["route-witness"] = hashlib.sha256(witness).hexdigest()
        record = json.loads(witness)
        if record["inputs"]["diagonal"]!=hashes["diagonal"]:
            raise ValueError("Changed witness mesh")
        vertex = np.array(record["vertex_um"])
        pivot,frame,fraction,drift = yaw_witness(a,b,vertex,yaw+.15)
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        tri = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
        uv = tri[:,:,[0,2]]
        near = tri[((uv.min(axis=1)<=np.maximum(a,b)+6000)&(uv.max(axis=1)>=np.minimum(a,b)-6000)).all(axis=1)]
        if sensitivity:
            bounds = [dict(error_deg=e,**refine(near,a,b,yaw,yaw_error_deg=e))
                      for e in (0,.01,.025,.05,.075,.1,.15)]
            samples = []
            for height in (930,931):
                center = np.array([pivot[0],height-50,pivot[1]])
                gap = -swept_peak((near-center)@frame,np.zeros(2),np.zeros(2),4000)
                samples.append(dict(standoff_um=height,gap_um=gap))
            results[filename] = dict(bounds=bounds,witness=samples)
            continue
        results[filename] = [refine(near,a,b,yaw,divisions=n) for n in (1,2,4,8)]
    if sensitivity:
        return dict(inputs=hashes,target=prior["target"],yaw_deg=yaw,witness_yaw_deg=yaw+.15,
                    fraction=fraction,drift_um=drift.tolist(),frame=frame.tolist(),results=results)
    return dict(inputs=hashes,target=prior["target"],yaw_deg=yaw,drift_um=200,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sensitivity",action="store_true",help="Bound yaw error and replay a shifted pose")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           sensitivity=parser.parse_args().sensitivity),
                     indent=2,allow_nan=False))
