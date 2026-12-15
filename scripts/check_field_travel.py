"""Compare closed planar field-center routes for archived job 400 schedules."""
import argparse
import hashlib
from itertools import permutations, product
import json
import math
from pathlib import Path

from scripts.check_probe_order import protected_by_votes


def center(angle,offset_um):
    theta = math.radians(angle)
    c,s = math.cos(theta),math.sin(theta)
    return 16.005*c-offset_um*s/1000,16.005*s+offset_um*c/1000


def rest_time(distance_mm,speed_mm_s,acceleration_mm_s2):
    """Symmetric rest-to-rest motion with a speed ceiling."""
    if distance_mm<=speed_mm_s**2/acceleration_mm_s2:
        return 2*math.sqrt(distance_mm/acceleration_mm_s2)
    return distance_mm/speed_mm_s+speed_mm_s/acceleration_mm_s2


def motion_time(stops,lengths,speed,acceleration,*,roll_speed_deg_s,roll_acceleration_deg_s2,settle_ms,concurrent):
    # The square field uses 45° at home and at each cardinal view.
    rolls = [45]+[(angle+45)%90 for angle,_,_ in stops]+[45]
    times = []
    waits = 0
    for i,d in enumerate(lengths):
        translation = rest_time(d,speed,acceleration)
        rotation = rest_time(abs(rolls[i+1]-rolls[i]),roll_speed_deg_s,roll_acceleration_deg_s2)
        times.append(max(translation,rotation) if concurrent else translation+rotation)
        if i<len(stops) and (d or rotation):
            waits += 1
    return math.fsum(times)+waits*settle_ms/1000


def route(angles,case,speed,acceleration,motion=None):
    groups = []
    for angle,counts in zip(angles,case["counts"],strict=True):
        stops = [(angle,x,n) for x,n in zip(case["offsets_um"],counts,strict=True) if n]
        groups.append(list(permutations(stops)))
    home = center(0,0)
    best = None
    for order in permutations(range(len(angles))):
        for blocks in product(*(groups[i] for i in order)):
            stops = sum(blocks,())
            path = [home]+[center(a,x) for a,x,_ in stops]+[home]
            lengths = [math.dist(a,b) for a,b in zip(path,path[1:])]
            duration = (motion_time(stops,lengths,speed,acceleration,**motion) if motion else
                        math.fsum(rest_time(d,speed,acceleration) for d in lengths))
            candidate = duration,math.fsum(lengths),stops
            if best is None or candidate<best:
                best = candidate
    duration,distance,stops = best
    return dict(pitch_um=case["pitch_um"],move_cap=case["move_cap"],visits=case["visits"],
                travel_ms=round(duration*1000,6),distance_mm=round(distance,6),
                stops=[dict(angle_deg=a,offset_um=x,exposures=n) for a,x,n in stops])


def compare(prior,speed,acceleration,motion=None):
    routes = []
    for case in prior["cases"]:
        if case["status"]!="optimal":
            continue
        totals = case["directional_totals"]
        if len(totals)!=13 or not all(protected_by_votes(v,2) for v in totals.values()):
            raise ValueError("Incomplete inspection coverage")
        routes.append(route(prior["angles_deg"],case,speed,acceleration,motion))
    shorter,longer = [min((r for r in routes if r["visits"]==n),key=lambda r:r["travel_ms"]) for n in (16,17)]
    return dict(speed_mm_s=speed,
                acceleration_mm_s2=acceleration,routes=routes,
                equal_exposure_ms=round(shorter["travel_ms"]-longer["travel_ms"],6))


def roll_study(prior):
    cases = []
    for concurrent in (False,True):
        for speed in (90,180):
            motion = dict(roll_speed_deg_s=speed,roll_acceleration_deg_s2=speed**2/22.5,
                          settle_ms=10,concurrent=concurrent)
            case = compare(prior,100,1000,motion)
            case["routes"] = [min((r for r in case["routes"] if r["visits"]==n),
                                  key=lambda r:r["travel_ms"]) for n in (16,17)]
            cases.append(dict(**motion,**case))
    return cases


def study(data,roll=False):
    raw = (data/"workcell-web-400-moves.json").read_bytes()
    prior = json.loads(raw)
    return dict(control_sha256=hashlib.sha256(raw).hexdigest(),
                cases=roll_study(prior) if roll else [compare(prior,100,a) for a in (500,1000,2000)])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roll",action="store_true",help="Include sensor roll and stop settling")
    print(json.dumps(study(Path("docs/physical_ai"),parser.parse_args().roll),indent=2))
