"""Constrain the job 400 corner witness to the third leg's scheduled roll."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

from scripts.check_field_clearance import swept_peak
from scripts.check_tilted_approach import approach_gap
from scripts.check_return_contact import position,reach_time
from scripts.check_field_travel import rest_time


def head_frame(normal,yaw):
    """Apply world XZ field orientation, then tilt the normal toward the witness."""
    axis = np.cross([0.,1.,0.],normal)
    size = np.linalg.norm(axis)
    tilt = Rotation.from_rotvec(axis*math.atan2(size,normal[1])/size) if size else Rotation.identity()
    return (tilt*Rotation.from_euler("y",-yaw,degrees=True)).as_matrix()


def yaw_half_width(span_deg):
    """Half-width of a square enclosing the whole yaw interval at its midpoint."""
    angle = min(math.pi/4,math.radians(abs(span_deg))/2)
    return 4000*(math.cos(angle)+math.sin(angle))


def concurrent_bounds(near,a,b,normal,height,first,last,route,motion,divisions):
    """Enclose each monotone rotation interval and sweep it along the whole subleg."""
    distance = np.linalg.norm(b-a)/1000
    linear = motion["speed_mm_s"],motion["acceleration_mm_s2"]
    angular = route["roll_speed_deg_s"],route["roll_acceleration_deg_s2"]
    move = rest_time(distance,*linear)
    stop = max(move,rest_time(abs(last-first),*angular))

    def pose(t):
        x,z = a+(b-a)*position(t,distance,*linear)/distance
        yaw = first+math.copysign(position(t,abs(last-first),*angular),last-first)
        return np.array([x,height,z]),yaw

    phases = []
    for label,start,end in (("translation",0,move),("remaining_roll",move,stop)):
        if end<=start:
            continue
        times = np.linspace(start,end,divisions+1)
        gaps = []
        samples = []
        for t,u in zip(times,times[1:]):
            p,y = pose(t)
            q,z = pose(u)
            frame = head_frame(normal,(y+z)/2)
            gaps.append(approach_gap((near-q)@frame,(q-p)@frame,half=yaw_half_width(z-y)))
        i = int(np.argmin(gaps))
        # Include attainable gaps within the limiting interval to tighten the upper bound.
        for t in np.r_[times,np.linspace(times[i],times[i+1],65)[1:-1]]:
            pivot,yaw = pose(t)
            frame = head_frame(normal,yaw)
            samples.append(-swept_peak((near-pivot)@frame,np.zeros(2),np.zeros(2),4000))
        phases.append(dict(phase=label,duration_ms=1000*(end-start),lower_um=min(gaps),
                           upper_um=min(samples),limiting_ms=(times[i:i+2]*1000).tolist()))
    return dict(divisions=divisions,phases=phases)


def study(root,data,*,bound=False):
    keys = ("route-witness","recovery-routes","site-recovery","dropout-travel","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    witness,closed,recovery,motion,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    for parent,key in ((witness,"recovery-routes"),(closed,"site-recovery"),
                       (recovery,"dropout-travel"),(closed,"diagonal")):
        if parent["inputs"][key]!=hashes[key]:
            raise ValueError("Changed reference")
    normal = np.array(witness["frame"])[:,1]
    vertex = np.array(witness["vertex_um"])
    free = head_frame(normal,0).T@np.array(witness["frame"])
    free_yaw = math.degrees(math.atan2(free[2,0],free[0,0]))%90
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
        uv = triangles[:,:,[0,2]]
        rows = []
        for route in recovery["cases"][-1]["routes"]:
            mode = "concurrent" if route["concurrent"] else "serial"
            if bound and not route["concurrent"]:
                continue
            a,b = np.array(closed["paths_um"][mode][2:4])
            near = triangles[((uv.min(axis=1)<=np.maximum(a,b)+6000)&
                              (uv.max(axis=1)>=np.minimum(a,b)-6000)).all(axis=1)]
            first,last = [(s["angle_deg"]+45)%90 for s in route["stops"][1:3]]
            if bound:
                rows = [concurrent_bounds(near,a,b,normal,930+witness["vertical_shift_um"],
                                          first,last,route,motion,n) for n in (32,128)]
                continue
            length = np.linalg.norm(b-a)/1000
            for sequence in (["simultaneous_start"] if route["concurrent"] else ["translate_first","rotate_first"]):
                def evaluate(fraction):
                    elapsed = reach_time(length*fraction,length,motion["speed_mm_s"],motion["acceleration_mm_s2"])
                    yaw = first if sequence=="translate_first" else last
                    if route["concurrent"]:
                        delta = position(elapsed,abs(last-first),route["roll_speed_deg_s"],route["roll_acceleration_deg_s2"])
                        yaw = first+math.copysign(delta,last-first)
                    x,z = a+fraction*(b-a)
                    pivot = np.array([x,930+witness["vertical_shift_um"],z])
                    frame = head_frame(normal,yaw)
                    local = (vertex-pivot)@frame
                    gap = -swept_peak((near-pivot)@frame,np.zeros(2),np.zeros(2),4000)
                    return dict(fraction=fraction,yaw_deg=yaw,gap_um=gap,
                                decoded_vertex_outside_um=float(max(abs(local[[0,2]]))-4000))
                sample = evaluate(witness[mode+"_fraction"])
                worst = min((evaluate(t) for t in np.linspace(0,1,201)),key=lambda r:r["gap_um"])
                row = dict(sequence=sequence,witness=sample,sampled_minimum=worst)
                if not route["concurrent"]:
                    frame = head_frame(normal,sample["yaw_deg"])
                    pivot = np.array([b[0],930+witness["vertical_shift_um"],b[1]])
                    delta = np.array([b[0]-a[0],0,b[1]-a[1]])@frame
                    row["continuous_min_um"] = approach_gap((near-pivot)@frame,delta)
                rows.append(row)
        results[filename] = rows
    if bound:
        return dict(inputs=hashes,standoff_um=930,normal=normal.tolist(),results=results)
    return dict(inputs=hashes,free_yaw_deg=free_yaw,standoff_um=930,samples=201,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bound",action="store_true",help="Enclose simultaneous motion and remaining rotation")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           bound=parser.parse_args().bound),
                     indent=2,allow_nan=False))
