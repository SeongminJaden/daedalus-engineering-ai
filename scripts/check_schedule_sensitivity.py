"""Compare job 400 concurrent route choices across motion and settling assumptions."""
import hashlib
from itertools import permutations,product
import json
import math
from pathlib import Path

import numpy as np

from scripts.check_field_travel import center,rest_time


def route_orders(active):
    order = np.array(list(permutations(active)))
    home = np.full((len(order),1),-1)
    path = np.hstack([home,order,home])
    return path[:,:-1],path[:,1:]


def best_cycles(report,motion):
    points = [center(*stop) for stop in report["stops"]]+[center(0,0)]
    rolls = [(a+45)%90 for a,_ in report["stops"]]+[45]
    orders = {tuple(r["active"]):None for r in report["routes"]}
    for active in orders:
        orders[active] = route_orders(active)
    # Identical active sets share the same motion. Keep the lower exposure count.
    visits = {active:min(r["visits"] for r in report["routes"] if tuple(r["active"])==active)
              for active in orders}
    settings = next(r for r in report["clearance"]["routes"] if r["concurrent"])
    baseline = [r for r in report["routes"] if len(r["active"])==5 or
                (len(r["active"])==6 and r["visits"]==19)]
    cases = []
    for speed,accel,roll in product((50,100,150),(500,1000,1500),(45,90,135)):
        times = np.array([[1000*max(rest_time(math.dist(p,q),speed,accel),
                          rest_time(abs(a-b),roll,settings["roll_acceleration_deg_s2"]))
                          for q,b in zip(points,rolls)] for p,a in zip(points,rolls)])
        paths = []
        for active,(start,end) in orders.items():
            duration = times[start,end].sum(axis=1)
            i = int(duration.argmin())
            # Preserve the previously checked direction of travel on tied reverse tours.
            for row in baseline:
                if tuple(row["active"])==active:
                    order = row["modes"]["concurrent"]["order"]
                    j = int(np.flatnonzero((end[:,:-1]==order).all(axis=1))[0])
                    if abs(duration[i]-duration[j])<1e-9:
                        i = j
            paths.append(dict(order=end[i,:-1].tolist(),motion_ms=round(float(duration[i]),6),
                              visits=visits[active]))
        def total(path,settle):
            return path["motion_ms"]+len(path["order"])*settle+path["visits"]*motion["exposure_ms"]
        five, = [p for p in paths if len(p["order"])==5]
        # A longer stop list can win only below its intersection with the five-stop line.
        threshold = max((total(five,0)-total(p,0))/(len(p["order"])-5) for p in paths if p!=five)
        fixed = []
        for row in baseline:
            order = row["modes"]["concurrent"]["order"]
            path = [-1]+order+[-1]
            duration = sum(times[i,j] for i,j in zip(path,path[1:]))
            fixed.append(dict(order=order,motion_ms=round(float(duration),6),visits=row["visits"]))
        winners = []
        for settle in (5,10,15,20):
            best = min(paths,key=lambda p:(total(p,settle),len(p["order"])))
            penalties = {str(len(p["order"])):round(total(p,settle)-total(best,settle),6) for p in fixed}
            winners.append(dict(fixed_penalty_ms=penalties,settle_ms=settle,path_index=paths.index(best),total_ms=round(total(best,settle),6),
                                saving_vs_five_ms=round(total(five,settle)-total(best,settle),6)))
        cases.append(dict(speed_mm_s=speed,acceleration_mm_s2=accel,roll_speed_deg_s=roll,
                          five_stop_break_even_ms=round(threshold,6),paths=paths,winners=winners))
    return cases


def study(data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in ("schedule-travel","dropout-travel")}
    report,motion = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if report["inputs"]["dropout-travel"]!=hashes["dropout-travel"]:
        raise ValueError("Changed motion controls")
    return dict(inputs=hashes,exposure_ms=motion["exposure_ms"],cases=best_cycles(report,motion))


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
