"""Verify the remaining concurrent winners of the job 400 motion grid."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_relocated_route import clearance
from scripts.check_return_contact import position,reach_time
from scripts.check_field_travel import center
from scripts.check_scheduled_yaw import head_frame
from scripts.check_field_clearance import swept_peak


def witness(root,control,reference,route,motion,*,reverse=False):
    """Replay a near-corner hit on the third leg with bounded tracking error."""
    a,b = np.array([center(s["angle_deg"],s["offset_um"]) for s in route["stops"][1:3]])*1000
    distance = np.linalg.norm(b-a)/1000
    t = reach_time(.605*distance,distance,motion["speed_mm_s"],motion["acceleration_mm_s2"])
    yaw = 78.75-position(t,33.75,route["roll_speed_deg_s"],route["roll_acceleration_deg_s2"])
    actual = yaw+2.2
    angle = np.deg2rad(actual+135)
    direction = np.array([np.cos(angle),0.,np.sin(angle)])
    tilt = np.deg2rad(2)
    frame = head_frame(direction*np.sin(tilt)+[0,np.cos(tilt),0],actual)
    vertex = np.array(reference["vertex_um"])
    pivot = vertex-5649.5*direction
    pivot[1] = 880
    drift = pivot[[0,2]]-(a+.605*(b-a))
    if reverse:
        # Same center, tilt and tracking error on the reverse segment.
        t = reach_time(.395*distance,distance,motion["speed_mm_s"],motion["acceleration_mm_s2"])
        yaw = 45+position(t,33.75,route["roll_speed_deg_s"],route["roll_acceleration_deg_s2"])
        frame = head_frame(frame[:,1],yaw+2.2)
    gaps = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]-pivot
        uv = triangles[:,:,[0,2]]
        keep = ((uv.min(axis=1)<=6000)&(uv.max(axis=1)>=-6000)).all(axis=1)
        gaps[filename] = -swept_peak(triangles[keep]@frame,np.zeros(2),np.zeros(2),4000)
    return dict(time_s=t,yaw_deg=yaw,tracking_error_deg=2.2,drift_um=drift.tolist(),
                vertex_local_um=((vertex-pivot)@frame).tolist(),normal_gap_um=gaps)


def study(root,data):
    keys = ("schedule-sensitivity","schedule-travel","five-stop","diagonal","recovery-routes","profile-clearance","route-witness")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    timing,travel,five,control,archive,profiles,reference = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(profiles["inputs"][key]!=hashes[key] for key in keys[:4]) or
            travel["inputs"]["recovery-routes"]!=hashes["recovery-routes"]):
        raise ValueError("Changed profile controls")
    def indices(route):
        return [travel["stops"].index([s["angle_deg"],s["offset_um"]]) for s in route["stops"]]
    fixed = [indices(r) for p in (five,travel["clearance"]) for r in p["routes"] if r["concurrent"]]
    serial, = [r for r in five["routes"] if not r["concurrent"]]
    cases = []
    reused = 0
    for case in timing["cases"]:
        motion = {k:case[k] for k in ("speed_mm_s","acceleration_mm_s2","roll_speed_deg_s")}
        extra = []
        for winner in case["winners"]:
            order = case["paths"][winner["path_index"]]["order"]
            if order in fixed:
                rows = profiles["results"][str(len(order))]["cases"]
                matched, = [row for row in rows if all(row[k]==v for k,v in motion.items())]
                if matched["minimum_um"]<0:
                    raise ValueError("Fixed route failed clearance")
                reused += 1
            elif order==indices(serial):
                extra.append(winner)
            else:
                raise ValueError("Unexpected winning order")
        if not extra:
            continue
        # Same spatial order as the serial reference, now with both axes starting together.
        route = dict(serial,concurrent=True,roll_speed_deg_s=motion["roll_speed_deg_s"])
        replay = clearance(root,hashes,[serial,route],motion,control,archive,5)
        results = {f:{name:v["concurrent"] for name,v in sites.items()}
                   for f,sites in replay["results"].items()}
        cases.append(dict(**motion,order=indices(route),winners=extra,results=results,
                          witness=witness(root,control,reference,route,motion)))
    return dict(inputs=hashes,reused=reused,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
