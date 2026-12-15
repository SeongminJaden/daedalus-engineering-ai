"""Full closed-path clearance budgets for the job 400 recovery schedules."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_travel import center
from scripts.check_recovery_approach import reserve_bound


def paths(plan,*,stop_count=6):
    home = center(0,0)
    routes = {}
    for r in plan["routes"]:
        points = [home]+[center(s["angle_deg"],s["offset_um"]) for s in r["stops"]]+[home]
        routes["concurrent" if r["concurrent"] else "serial"] = np.array(points)*1000
    if set(routes)!={"serial","concurrent"} or any(len(p)!=stop_count+2 for p in routes.values()):
        raise ValueError("Expected both schedules at the specified stop count")
    return routes


def study(root,data):
    raw = {key:(data/f"workcell-web-400-{key}.json").read_bytes()
           for key in ("recovery-tilt","site-recovery","diagonal")}
    prior,recovery,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(prior["inputs"][k]!=hashes[k] for k in ("site-recovery","diagonal")):
        raise ValueError("Changed controls")
    _,capped,full = recovery["cases"]
    routes = paths(full)
    for key,path in paths(capped).items():
        if not np.array_equal(path,routes[key]):
            raise ValueError("The two allocations need separate paths")
    all_points = np.vstack(list(routes.values()))
    # Cover the circumradius, drift and projected reserve with room to spare.
    low,high = all_points.min(axis=0)-6000,all_points.max(axis=0)+6000
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        single, = prior["results"][filename]
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6
        uv = triangles[:,:,[0,2]]
        lo,hi = uv.min(axis=1),uv.max(axis=1)
        rows = {}
        for name,reference in single["rows"].items():
            tray,j = map(int,name.split("-")[1:])
            axis = np.array([60+270*tray+(j%3-1)*70,-620-(j//3-1)*70])*1000
            local = triangles[((lo<=axis+high)&(hi>=axis+low)).all(axis=1)]-[axis[0],787000,axis[1]]
            cache = {}
            rows[name] = {}
            for mode,points in routes.items():
                legs = []
                for i,(a,b) in enumerate(zip(points,points[1:])):
                    key = (tuple(a),tuple(b))
                    if key not in cache:
                        segment = local-[b[0],0,b[1]]
                        delta = np.array([b[0]-a[0],0,b[1]-a[1]])
                        cache[key] = [reserve_bound(segment,delta,single["standoff_um"],free_yaw=y)
                                      for y in (False,True)]
                    fixed,free = cache[key]
                    if i==5 and abs(fixed["margin_um"]-reference["continuous"]["margin_um"])>1e-6:
                        raise ValueError("Final feed does not reproduce the archived bound")
                    legs.append([fixed["sufficient_standoff_um"],free["sufficient_standoff_um"]])
                rows[name][mode] = legs
        results[filename] = {}
        for mode in routes:
            values = np.array([row[mode] for row in rows.values()])
            envelope = values.max(axis=0)
            results[filename][mode] = dict(
                positions=len(rows),leg_maxima_um=envelope.tolist(),
                limiting_sites=[name for name,row in rows.items() if np.max(row[mode])==envelope.max()],
                site_maxima_um={name:np.max(row[mode],axis=0).tolist() for name,row in rows.items()})
    return dict(inputs=hashes,columns=["aligned_um","any_yaw_um"],
                paths_um={k:v.tolist() for k,v in routes.items()},results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
