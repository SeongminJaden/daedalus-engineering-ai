"""Recheck fixed job 400 circuits when concurrent translation and roll rates vary."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_recovery_routes import paths
from scripts.check_scheduled_yaw import scheduled_circuit


def study(root,data):
    keys = ("schedule-sensitivity","schedule-travel","five-stop","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    timing,travel,five,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (timing["inputs"]["schedule-travel"]!=hashes["schedule-travel"] or
            travel["inputs"]["five-stop"]!=hashes["five-stop"] or
            any(plan["inputs"]["diagonal"]!=hashes["diagonal"] for plan in (five,travel))):
        raise ValueError("Changed timing or geometry")
    target = "bushing-3-4"
    path = root/"decoded.glb"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=control["sha256"][path.name]:
        raise ValueError("Changed decoded scene")
    scene = trimesh.load_scene(path,process=False).dump()
    triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
    results = {}
    for count,plan in ((5,five),(6,travel["clearance"])):
        if (plan["standoff_um"],plan["drift_um"],plan["yaw_error_deg"])!=(930,200,5):
            raise ValueError("Unexpected clearance assumptions")
        # An arbitrary-yaw bound over the same spatial segments is independent of axis timing.
        margins = {filename:{name:v["concurrent"]["any_yaw_margin_um"] for name,v in sites.items()}
                   for filename,sites in plan["results"].items()}
        if [(f,n) for f,sites in margins.items() for n,m in sites.items() if m<0]!=[(path.name,target)]:
            raise ValueError("Unresolved sites changed")
        points = paths(plan,stop_count=count)["concurrent"]
        route, = [r for r in plan["routes"] if r["concurrent"]]
        uv = triangles[:,:,[0,2]]
        keep = ((uv.min(axis=1)<=points.max(axis=0)+6000)&(uv.max(axis=1)>=points.min(axis=0)-6000)).all(axis=1)
        local = triangles[keep]
        cases = []
        for case in timing["cases"]:
            motion = {k:case[k] for k in ("speed_mm_s","acceleration_mm_s2","roll_speed_deg_s")}
            updated = dict(route,roll_speed_deg_s=motion["roll_speed_deg_s"])
            result, = scheduled_circuit(local,points,updated,motion,200,yaw_error=5)
            legs = [min(leg.values()) for leg in result["legs"]]
            cases.append(dict(**motion,leg_margins_um=legs,minimum_um=min(legs)))
        results[str(count)] = dict(source_min_um=min(margins["workcell.glb"].values()),
            other_decoded_min_um=min(v for k,v in margins[path.name].items() if k!=target),cases=cases)
    return dict(inputs=hashes,target=target,standoff_um=930,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
