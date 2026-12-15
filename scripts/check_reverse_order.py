"""Check whether reversing a time-optimal concurrent tour preserves the reserve."""
import hashlib
from itertools import permutations
import json
import math
from pathlib import Path

from scripts.check_alternate_order import witness
from scripts.check_field_travel import center,motion_time
from scripts.check_relocated_route import clearance


def rank_orders(travel,case,exposure_ms):
    """Enumerate all eligible closed visits including the reverse of each order."""
    durations = []
    for group in travel["routes"]:
        for order in permutations(group["active"]):
            stops = [(*travel["stops"][i],1) for i in order]
            points = [center(0,0)]+[center(a,x) for a,x,_ in stops]+[center(0,0)]
            distances = [math.dist(a,b) for a,b in zip(points,points[1:])]
            move = motion_time(stops,distances,case["speed_mm_s"],case["acceleration_mm_s2"],
                roll_speed_deg_s=case["roll_speed_deg_s"],roll_acceleration_deg_s2=360,
                settle_ms=0,concurrent=True)
            durations.append((1000*move+group["visits"]*exposure_ms,order,group["visits"]))
    rows = []
    for winner in case["winners"]:
        settle = winner["settle_ms"]
        ranked = sorted((round(t+len(order)*settle,6),order,n) for t,order,n in durations)
        best = ranked[0][0]
        winners = [order for t,order,n in ranked if t==best]
        if abs(best-winner["total_ms"])>1e-5 or set(winners)!={tuple(case["order"]),tuple(reversed(case["order"]))}:
            raise ValueError("Unexpected time optimum")
        rows.append(dict(settle_ms=settle,total_ms=best,runner_up_ms=ranked[len(winners)][0],
                         savings_ms=winner["fixed_penalty_ms"]["5"]))
    return rows


def study(root,data):
    keys = ("alternate-order","schedule-travel","five-stop","diagonal","recovery-routes","dropout-travel","route-witness")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,travel,five,control,archive,timing,reference = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (prior["inputs"]["route-witness"]!=hashes["route-witness"] or any(prior["inputs"][k]!=hashes[k] for k in keys[1:5]) or
            travel["inputs"]["dropout-travel"]!=hashes["dropout-travel"]):
        raise ValueError("Changed schedule inputs")
    serial, = [r for r in five["routes"] if not r["concurrent"]]
    rows = []
    for case in prior["cases"]:
        order = [travel["stops"].index([s["angle_deg"],s["offset_um"]]) for s in serial["stops"]]
        if order!=case["order"]:
            raise ValueError("Different forward circuit")
        motion = {k:case[k] for k in ("speed_mm_s","acceleration_mm_s2","roll_speed_deg_s")}
        reverse = dict(serial,concurrent=True,stops=serial["stops"][::-1],roll_speed_deg_s=motion["roll_speed_deg_s"])
        replay = clearance(root,hashes,[serial,reverse],motion,control,archive,5)
        results = {f:{name:v["concurrent"] for name,v in sites.items()}
                   for f,sites in replay["results"].items()}
        paired = witness(root,control,reference,dict(serial,roll_speed_deg_s=motion["roll_speed_deg_s"]),motion,reverse=True)
        rows.append(dict(**motion,paired=paired,order=order[::-1],timings=rank_orders(travel,case,timing["exposure_ms"]),
                         results=results))
    return dict(inputs=hashes,cases=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
