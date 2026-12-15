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


def slab_margin(near,p,q,y,z,drift,corner=50,*,yaw_error=0):
    """Lower vertical separation below a 100 µm normal slab at arbitrary tilts through 2°."""
    tilt = math.radians(2)
    radius = 4000*math.sqrt(2)
    pad = drift+radius*(1-math.cos(tilt))+100*math.sin(tilt)
    angle = math.radians((y+z)/2)
    c,s = math.cos(angle),math.sin(angle)
    start,end = p[[0,2]],q[[0,2]]
    # Outside the four corner squares, at least one coordinate is <= 4000-corner.
    interior = math.hypot(4000,4000-corner)
    peak = swept_peak(near,start,end,half=radius+pad)
    lower = p[1]-100-interior*math.sin(tilt)-peak
    # Enclose each rotated corner by its midpoint square plus the yaw arc chord.
    # Include bounded tracking error at both ends of the yaw interval.
    span = abs(z-y)+2*yaw_error
    half = corner/math.sqrt(2)+pad+2*radius*math.sin(math.radians(span)/4)
    for i in (-1,1):
        for j in (-1,1):
            offset = (4000-corner/2)*np.array([i*c-j*s,i*s+j*c])
            high = swept_peak(near,start+offset,end+offset,half=half)
            lower = min(lower,p[1]-100-radius*math.sin(tilt)-high)
    return float(lower)


def concurrent_bounds(near,a,b,normal,height,first,last,route,motion,divisions,*,drift=None,yaw_error=0):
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
            if drift is not None:
                gaps.append(slab_margin(near,p,q,y,z,drift,yaw_error=yaw_error))
                continue
            frame = head_frame(normal,(y+z)/2)
            gaps.append(approach_gap((near-q)@frame,(q-p)@frame,half=yaw_half_width(z-y)))
        i = int(np.argmin(gaps))
        if drift is not None:
            phases.append(dict(phase=label,margin_um=min(gaps),limiting_ms=(times[i:i+2]*1000).tolist()))
            continue
        # Include attainable gaps within the limiting interval to tighten the upper bound.
        for t in np.r_[times,np.linspace(times[i],times[i+1],65)[1:-1]]:
            pivot,yaw = pose(t)
            frame = head_frame(normal,yaw)
            samples.append(-swept_peak((near-pivot)@frame,np.zeros(2),np.zeros(2),4000))
        phases.append(dict(phase=label,duration_ms=1000*(end-start),lower_um=min(gaps),
                           upper_um=min(samples),limiting_ms=(times[i:i+2]*1000).tolist()))
    if drift is not None:
        return dict(divisions=divisions,drift_um=drift,phases=phases)
    return dict(divisions=divisions,phases=phases)


def scheduled_circuit(triangles,points,route,motion,drift,divisions=32,*,yaw_error=0):
    """Test full travel and stationary rotations at the limiting bushing."""
    rolls = [45]+[(s["angle_deg"]+45)%90 for s in route["stops"]]+[45]
    uv = triangles[:,:,[0,2]]
    lo,hi = uv.min(axis=1),uv.max(axis=1)
    cases = []
    for sequence in (["simultaneous_start"] if route["concurrent"] else ["translate_first","rotate_first"]):
        legs = []
        for a,b,first,last in zip(points[:-1],points[1:],rolls[:-1],rolls[1:],strict=True):
            keep = ((lo<=np.maximum(a,b)+6000)&(hi>=np.minimum(a,b)-6000)).all(axis=1)
            near = triangles[keep]
            p,q = (np.array([x,880,z]) for x,z in (a,b))
            if route["concurrent"] and first!=last:
                bounds = concurrent_bounds(near,a,b,None,880,first,last,route,motion,divisions,drift=drift,yaw_error=yaw_error)
                phases = {r["phase"]:r["margin_um"] for r in bounds["phases"]}
            else:
                yaw,pivot = (first,q) if sequence=="translate_first" else (last,p)
                phases = {"translation":slab_margin(near,p,q,yaw,yaw,drift,yaw_error=yaw_error)}
                if first!=last:
                    angles = np.linspace(first,last,divisions+1)
                    phases["stationary_roll"] = min(slab_margin(near,pivot,pivot,y,z,drift,yaw_error=yaw_error)
                                                    for y,z in zip(angles,angles[1:]))
            legs.append(phases)
        cases.append(dict(sequence=sequence,drift_um=drift,legs=legs,
                          margin_um=min(min(r.values()) for r in legs)))
    return cases


def study(root,data,*,bound=False,slab=False,circuit=False,yaw_budget=False):
    bound = bound or slab
    keys = ("route-witness","recovery-routes","site-recovery","dropout-travel","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    witness,closed,recovery,motion,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    for parent,key in ((witness,"recovery-routes"),(closed,"site-recovery"),
                       (recovery,"dropout-travel"),(closed,"diagonal")):
        if parent["inputs"][key]!=hashes[key]:
            raise ValueError("Changed reference")
    if yaw_budget:
        raw_error = (data/"workcell-web-400-yaw-error.json").read_bytes()
        hashes["yaw-error"] = hashlib.sha256(raw_error).hexdigest()
        error_pose = json.loads(raw_error)
        if any(error_pose["inputs"][k]!=hashes[k] for k in ("route-witness","recovery-routes","diagonal","site-recovery")):
            raise ValueError("Changed yaw witness")
        replay = {}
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
            if yaw_budget:
                points = np.array(closed["paths_um"][mode])
                if not route["concurrent"]:
                    a,b = points[2:4]
                    x,z = a+error_pose["fraction"]*(b-a)+error_pose["drift_um"]
                    keep = ((uv.min(axis=1)<=[x+6000,z+6000])&(uv.max(axis=1)>=[x-6000,z-6000])).all(axis=1)
                    local = triangles[keep]-[x,880,z]
                    fixed_normal = np.array(error_pose["frame"])[:,1]
                    comparison = {}
                    for label,stop in zip(("translate_first","rotate_first"),route["stops"][1:3],strict=True):
                        yaw = (stop["angle_deg"]+45)%90+.15
                        frame = head_frame(fixed_normal,yaw)
                        gap = -swept_peak(local@frame,np.zeros(2),np.zeros(2),4000)
                        comparison[label] = dict(yaw_deg=yaw,normal_gap_um=gap)
                    if abs(comparison["translate_first"]["normal_gap_um"]-error_pose["results"][filename]["witness"][0]["gap_um"])>1e-6:
                        raise ValueError("Yaw witness failed to replay")
                    replay[filename] = comparison
                for error in (.15,1,5):
                    for row in scheduled_circuit(triangles,points,route,motion,200,yaw_error=error):
                        rows.append(dict(yaw_error_deg=error,**row))
                continue
            if circuit:
                points = np.array(closed["paths_um"][mode])
                for drift in (0,100,200):
                    rows.extend(scheduled_circuit(triangles,points,route,motion,drift))
                continue
            if bound and not route["concurrent"]:
                continue
            a,b = np.array(closed["paths_um"][mode][2:4])
            near = triangles[((uv.min(axis=1)<=np.maximum(a,b)+6000)&
                              (uv.max(axis=1)>=np.minimum(a,b)-6000)).all(axis=1)]
            first,last = [(s["angle_deg"]+45)%90 for s in route["stops"][1:3]]
            if slab:
                rows = [concurrent_bounds(near,a,b,normal,880,first,last,route,motion,32,drift=drift)
                        for drift in (0,100,200)]
                continue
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
    if yaw_budget:
        return dict(inputs=hashes,target=witness["target"],divisions=32,standoff_um=930,
                    same_position=replay,results=results)
    if circuit:
        return dict(inputs=hashes,target=witness["target"],divisions=32,standoff_um=930,results=results)
    if slab:
        return dict(inputs=hashes,standoff_um=930,reserve_um=100,tilt_limit_deg=2,
                    downward_error_um=50,corner_side_um=50,results=results)
    if bound:
        return dict(inputs=hashes,standoff_um=930,normal=normal.tolist(),results=results)
    return dict(inputs=hashes,free_yaw_deg=free_yaw,standoff_um=930,samples=201,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--yaw-budget",action="store_true",help="Compare motion orders with bounded yaw error")
    mode.add_argument("--circuit",action="store_true",help="Compare scheduled motion orders over all seven legs")
    mode.add_argument("--slab",action="store_true",help="Bound the clearance slab for all tilt directions and drift")
    mode.add_argument("--bound",action="store_true",help="Enclose simultaneous motion and remaining rotation")
    args = parser.parse_args()
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           bound=args.bound,slab=args.slab,circuit=args.circuit,yaw_budget=args.yaw_budget),
                     indent=2,allow_nan=False))
