"""Compare all maximum-error schedules at the same job 400 exposure budget."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.check_field_travel import closed_route
from scripts.check_relocated_route import clearance


def passing(stops,parts,gate,pooled):
    angles = [a for a,_ in stops]
    if pooled:
        angles[-1] = 292.5
    choices = np.indices((5,)*len(stops)).reshape(len(stops),-1).T
    choices = choices[choices.sum(axis=1)<=20]
    hits = np.array([[sum(x>gate for x in rank) for rank in rows] for rows in parts.values()])
    groups = np.array([[a==b for b in sorted(set(angles))] for a in angles],dtype=int)
    totals = (choices[:,None,:]*hits)@groups
    return choices[(np.sort(totals,axis=-1)[:,:,:-2].sum(axis=-1)>=4).all(axis=1)].tolist()


def study(data,root):
    keys = ("five-stop","sixth-schedule","remaining-occlusion","relocated-occlusion","dropout-travel","diagonal","recovery-routes")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,plan,rest,first,motion,control,archive = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(prior["inputs"][k]!=hashes[k] for k in ("sixth-schedule","dropout-travel","diagonal","recovery-routes"))
            or any(plan["inputs"][k]!=hashes[k] for k in ("remaining-occlusion","relocated-occlusion"))):
        raise ValueError("Changed schedule controls")
    stops = plan["stops"]
    refs = rest["views"]+[first,prior["new_view"]]
    parts = {name:[v["results"]["decoded.glb"][name]["floor_um"] for v in refs]
             for name in plan["rank_floors_um"]["decoded.glb"]}
    gate = np.nextafter(225+plan["pooled"]["exclusive_error_um"],-np.inf)
    choices = passing(stops,parts,gate,True)
    if sum(sum(c)==20 for c in choices)!=plan["pooled"]["optimal_count"] or choices!=passing(stops,parts,gate,False):
        raise ValueError("Fault models disagree")
    # Repeated exposures at one stop have no intervening travel.
    # Enumerate every stop order, including separated visits to the two 90° offsets.
    routes = {}
    rows = []
    for counts in choices:
        active = tuple(i for i,n in enumerate(counts) if n)
        key = active,sum(counts)
        if key not in routes:
            groups = [[((*stops[i],1),)] for i in active]
            modes = {}
            for old in prior["routes"]:
                settings = {k:old[k] for k in ("roll_speed_deg_s","roll_acceleration_deg_s2","settle_ms","concurrent")}
                path = closed_route(groups,motion["speed_mm_s"],motion["acceleration_mm_s2"],settings)
                order = [stops.index([s["angle_deg"],s["offset_um"]]) for s in path["stops"]]
                total = path["travel_ms"]+sum(counts)*motion["exposure_ms"]
                modes["concurrent" if old["concurrent"] else "serial"] = dict(order=order,
                    distance_mm=path["distance_mm"],total_ms=round(total,6),delta_ms=round(total-old["total_ms"],6))
            routes[key] = dict(active=list(active),visits=sum(counts),orders=math.factorial(len(active)),modes=modes)
        rows.append(dict(counts=counts,route_index=list(routes).index(key)))
    routes = list(routes.values())
    best = min(rows,key=lambda r:routes[r["route_index"]]["modes"]["concurrent"]["total_ms"])
    chosen = routes[best["route_index"]]
    replay = []
    for old in prior["routes"]:
        mode = chosen["modes"]["concurrent" if old["concurrent"] else "serial"]
        settings = {k:old[k] for k in ("roll_speed_deg_s","roll_acceleration_deg_s2","settle_ms","concurrent")}
        ordered = [dict(angle_deg=stops[i][0],offset_um=stops[i][1],exposures=best["counts"][i])
                   for i in mode["order"]]
        replay.append(dict(**settings,stops=ordered))
    check = clearance(root,hashes,replay,motion,control,archive,len(chosen["active"]))
    return dict(inputs=hashes,stops=stops,allocations=rows,routes=routes,best=best,clearance=check)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai"),Path("artifacts/beta/complex-workcell-001")),indent=2,allow_nan=False))
