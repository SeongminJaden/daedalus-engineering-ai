"""Replay the last feed of the six-stop job 400 inspection on all four trays."""
import argparse
import math
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak, tilt_envelope
from scripts.check_field_travel import center
from scripts.check_oblique_spots import pose_matrix
from scripts.check_tilted_approach import approach_gap


def final_feed(plan):
    paths = []
    for route in plan["routes"]:
        a,b = route["stops"][-2:]
        if a["angle_deg"]!=90 or b["angle_deg"]!=90:
            raise ValueError("Expected two consecutive 90 degree exposures")
        paths.append(tuple(center(90,s["offset_um"]) for s in (a,b)))
    if len(paths)!=2 or paths[0]!=paths[1]:
        raise ValueError("Motion modes disagree on the final feed")
    return np.array(paths[0])*1000


def feed_minimum(triangles,travel,standoff,angles):
    gaps = []
    for tilt in angles:
        for axis in (range(0,360,45) if tilt else [0]):
            rot = pose_matrix(axis,tilt)
            delta = travel@rot
            for shift in (-50,0,50):
                local = (triangles-[0,standoff+shift,0])@rot
                gaps.append((approach_gap(local,delta),tilt,axis,shift))
    gap,tilt,axis,shift = min(gaps)
    return dict(min_gap_um=gap,tilt_deg=tilt,axis_deg=axis,shift_um=shift,
                poses=len(gaps),below_reserve=sum(g<100 for g,*_ in gaps))


def reserve_bound(triangles,travel,standoff,tilt_deg=2,drift_um=200,reserve_um=100,*,free_yaw=False):
    """Enclose the tilted underside and the complete normal clearance slab."""
    pad,drop = tilt_envelope(tilt_deg)
    footprint = 4000*math.sqrt(2) if free_yaw else 4000+pad
    half = footprint+drift_um+reserve_um*math.sin(math.radians(tilt_deg))
    peak = swept_peak(triangles,-travel[[0,2]],np.zeros(2),half=half)
    # Bottom of the slab can be at most reserve_um below the lowest corner.
    required = peak+drop+50+reserve_um
    return dict(peak_um=peak,margin_um=standoff-required,sufficient_standoff_um=math.ceil(required))


def study(root,data,*,extended=False):
    keys = ("site-recovery","site-omission","diagonal","tilted-approach","paired-exposures")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    recovery,omission,control,prior,pair = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    for parent,child in ((recovery,"site-omission"),(omission,"diagonal"),
                         (omission,"paired-exposures"),(pair,"tilted-approach")):
        if parent["inputs"][child]!=hashes[child]:
            raise ValueError("Changed study inputs")
    if extended:
        raw_poses = (data/"workcell-web-400-magnitudes.json").read_bytes()
        hashes["magnitudes"] = hashlib.sha256(raw_poses).hexdigest()
        if recovery["inputs"]["magnitudes"]!=hashes["magnitudes"]:
            raise ValueError("Changed tilt poses")
        poses = json.loads(raw_poses)["results"]
    old,capped,full = recovery["cases"]
    start,end = final_feed(full)
    if (not np.allclose(final_feed(capped),[start,end]) or
            not np.allclose(final_feed(old)[1],end) or not np.allclose(end-start,[1750,0])):
        raise ValueError("Unexpected six-stop approach")
    travel = np.array([end[0]-start[0],0,end[1]-start[1]])
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6
        uv = triangles[:,:,[0,2]]
        lo,hi = uv.min(axis=1),uv.max(axis=1)
        radius = 4000*np.sqrt(2)
        angles = [c["tilt_deg"] for c in prior["results"][filename]["cases"]]
        heights = [pair["results"][filename]["standoff_um"],omission["archive_standoff_um"]]
        if extended:
            heights = [omission["archive_standoff_um"]]
            angles = sorted({tilt for _,tilt in poses[filename]["poses"]})
            expected = {(axis,tilt) for tilt in angles for axis in (range(0,360,45) if tilt else [0])}
            if expected!=set(map(tuple,poses[filename]["poses"])) or max(angles)!=2:
                raise ValueError("Unexpected orientation grid")
        rows = {h:{} for h in heights}
        for row in omission["results"][filename]["rows"]:
            name = row["name"]
            tray,j = map(int,name.split("-")[1:])
            axis = np.array([60+270*tray+(j%3-1)*70,-620-(j//3-1)*70])*1000
            keep = ((lo<=axis+end+radius)&(hi>=axis+start-radius)).all(axis=1)
            x,z = axis+end
            local = triangles[keep]-[x,787000,z]
            for h in heights:
                rows[h][name] = feed_minimum(local,travel,h,angles)
                if extended:
                    rows[h][name]["continuous"] = reserve_bound(local,travel,h)
        results[filename] = [dict(standoff_um=h,rows=values,
            failing=[k for k,r in values.items() if r["below_reserve"]],
            failing_targets=[k for k in recovery["targets"] if values[k]["below_reserve"]])
            for h,values in rows.items()]
    return dict(inputs=hashes,start_um=start.tolist(),end_um=end.tolist(),results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended",action="store_true",help="Check archived 2 degree poses and a continuous reserve bound")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           extended=parser.parse_args().extended),
                     indent=2,allow_nan=False))
