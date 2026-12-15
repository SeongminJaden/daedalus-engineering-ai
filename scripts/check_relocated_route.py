"""Closed travel and clearance for the relocated 2 µm job 400 inspection plan."""
import hashlib
from itertools import permutations
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_travel import closed_route
from scripts.check_recovery_approach import reserve_bound
from scripts.check_recovery_routes import paths
from scripts.check_scheduled_yaw import scheduled_circuit


def reroute(plan,reference,motion):
    choice, = plan["plans"]
    stops = plan["stops"]+[choice["stop"]]
    return optimize_routes(stops,choice["counts"],reference["cases"][-1]["routes"],motion)


def optimize_routes(stops,counts,previous,motion):
    groups = [list(permutations([(a,x,n) for (a,x),n in zip(stops,counts,strict=True)
                                 if a==angle and n])) for angle in sorted({a for (a,_),n in zip(stops,counts,strict=True) if n})]
    routes = []
    for old in previous:
        settings = {k:old[k] for k in ("roll_speed_deg_s","roll_acceleration_deg_s2","settle_ms","concurrent")}
        route = closed_route(groups,motion["speed_mm_s"],motion["acceleration_mm_s2"],settings)
        total = route["travel_ms"]+motion["exposure_ms"]*sum(counts)
        routes.append(dict(**settings,**route,total_ms=round(total,6),
                           same_count_delta_ms=round(route["travel_ms"]-old["travel_ms"],6)))
    return routes


def study(root,data):
    keys = ("height-recovery","site-recovery","dropout-travel","diagonal","recovery-routes")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    plan,reference,motion,control,archive = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(parent["inputs"][k]!=hashes[k] for parent in (plan,archive) for k in ("site-recovery","diagonal"))
            or reference["inputs"]["dropout-travel"]!=hashes["dropout-travel"]):
        raise ValueError("Changed route controls")
    routes = reroute(plan,reference,motion)
    return clearance(root,hashes,routes,motion,control,archive,6)


def clearance(root,hashes,routes,motion,control,archive,stop_count):
    points = paths(dict(routes=routes),stop_count=stop_count)
    all_points = np.vstack(list(points.values()))
    low,high = all_points.min(axis=0)-6000,all_points.max(axis=0)+6000
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6
        uv = triangles[:,:,[0,2]]
        lo,hi = uv.min(axis=1),uv.max(axis=1)
        results[filename] = {}
        for name in archive["results"][filename]["serial"]["site_maxima_um"]:
            tray,j = map(int,name.split("-")[1:])
            axis = np.array([60+270*tray+(j%3-1)*70,-620-(j//3-1)*70])*1000
            local = triangles[((lo<=axis+high)&(hi>=axis+low)).all(axis=1)]-[axis[0],787000,axis[1]]
            cache = {}
            rows = {}
            for route in routes:
                mode = "concurrent" if route["concurrent"] else "serial"
                legs = []
                for a,b in zip(points[mode][:-1],points[mode][1:],strict=True):
                    key = (tuple(a),tuple(b))
                    if key not in cache:
                        segment = local-[b[0],0,b[1]]
                        delta = np.array([b[0]-a[0],0,b[1]-a[1]])
                        cache[key] = reserve_bound(segment,delta,930,free_yaw=True)["margin_um"]
                    legs.append(cache[key])
                rows[mode] = dict(any_yaw_margin_um=min(legs),limiting_leg=int(np.argmin(legs))+1)
                if min(legs)<0:
                    rows[mode]["refined"] = scheduled_circuit(local,points[mode],route,motion,200,yaw_error=5)
            results[filename][name] = rows
    return dict(inputs=hashes,standoff_um=930,drift_um=200,yaw_error_deg=5,routes=routes,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
