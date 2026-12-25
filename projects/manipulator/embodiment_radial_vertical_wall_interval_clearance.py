"""Conservative separation of hollow stock on joint-linear interpolation of archived ticks."""
from collections import Counter
from itertools import combinations
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_prefix as prefix
from . import stock_interference as bounds

PARENT = "c64bf5b841d760379eaa7b165c14f86fa5810671d7c56ef1a3ec831e0e35f6e7"
PREFIX_SHA = "0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a"
HOLD_SHA = "26bda5236ef1e6e25a9704b25d48d641d07171ac416ead260ea8bdecdb746f52"
FINAL_PATH = prefix.ARCHIVE.with_name("embodiment-radial-vertical-wall-after-hold-v1.json")
HOLD_PATH = prefix.ARCHIVE.with_name("embodiment-radial-vertical-wall-fourth-hold-v1.json")
ARCHIVE = prefix.ARCHIVE.with_name("embodiment-radial-vertical-wall-interval-clearance-v1.json")
MAX_DEPTH = 3
CAD_BUDGET = 64


def route():
    pin = prefix.paths.radial.previous.pinned
    first = pin(prefix.ARCHIVE, PREFIX_SHA)
    hold = pin(HOLD_PATH, HOLD_SHA)
    final = pin(FINAL_PATH, PARENT)
    runs = [row["run"] for row in first["rows"]] + [hold] + [row["run"] for row in final["rows"]]
    if (not first["prefix_passed"] or not hold["passes"] or not final["final_waypoint_passed"]
            or any(src[k] != final[k] for src in (first, hold) for k in ("properties","task","model_sha256","control_hz"))):
        raise ValueError("Incompatible archived route")
    states, joins = [], []
    for index, run in enumerate(runs):
        trace = run["trace"]
        if prefix.timing.digest(trace) != run["trace_sha256"] or any(
                s["tick"] != i or s["time_s"] != i/32 for i,s in enumerate(trace)):
            raise ValueError("Trace identity or clock mismatch")
        if index and any(trace[0][k] != runs[index-1]["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
            raise ValueError("Discontinuous archived handoff")
        joins.append(len(states)-1 if index else 0)
        states.extend(s["q_rad"] for s in trace[int(bool(index)):])
    if joins != [0,40,80,128,200,240] or len(states) != 281:
        raise ValueError("Unexpected route duration")
    return final, np.asarray(states), joins, [r["trace_sha256"] for r in runs]


def audit():
    final, states, joins, hashes = route()
    paths = prefix.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02),(40,80,4))
    if paths.transfer.wall.properties(arm) != final["properties"]:
        raise ValueError("Mismatched stock assembly")
    bodies = {}
    for link in arm.links:
        sec = link.genome.section
        half = np.array([link.length_m, sec.outer_height_m, sec.outer_width_m])/2
        bodies[link.name] = (link.name,np.array([half[0],0.,0.]),half)
    adjacent = {frozenset((j.parent,j.child)) for j in arm.joints}
    pairs = [p for p in combinations(bodies,2) if frozenset(p) not in adjacent]
    radii = bounds._relative_radii(arm,bodies,pairs)
    if len(pairs) != 10:
        raise ValueError("Unexpected pair roster")
    measure = prefix.timing.physics.schedule.stock_evaluator(arm)
    cad = {}
    intervals = {}
    # Allocate the bounded CAD witness budget first to handoff-adjacent and fourth-leg intervals.
    priority = [127,128,199,200] + list(range(129,199)) + list(range(280))
    for tick in dict.fromkeys(priority):
        delta = states[tick+1] - states[tick]
        cache = {}
        def screen(pair, lo, hi, depth):
            mid = (lo+hi)/2
            q = states[tick]+mid*delta
            if mid not in cache:
                frames = forward_kinematics(arm,q).link_transforms
                cache[mid] = {n:(f[:3,3]+f[:3,:3]@bodies[n][1], f[:3,:3], bodies[n][2]) for n,f in frames.items()}
            a,b = (cache[mid][n] for n in pair)
            sat = bounds.box_projection_margin(*a,*b)
            loss = math.fsum(bounds._tracking_chord(r,abs(delta[i])*(hi-lo)/2,1.) for i,_,r in radii[pair])
            lower = bounds._tracking_lower(sat["projection_margin_m"]-sat["roundoff_guard_m"],loss)
            rec = dict(span=[lo,hi], lower_mm=1000*lower, motion_bound_mm=1000*loss)
            if lower > 1e-9:  # positive margin beyond one nanometre in model coordinates
                return [dict(rec,status="certified")]
            if depth < MAX_DEPTH:
                return screen(pair,lo,mid,depth+1)+screen(pair,mid,hi,depth+1)
            key = (tick,mid)
            if key not in cad and len(cad)<CAD_BUDGET:
                cad[key] = {tuple(p["pair"]):p for p in measure(dict(tick=tick,q_rad=q.tolist()))["pairs"]}
            witness = cad.get(key,{}).get(pair)
            return [dict(rec,status="witnessed_overlap" if witness and witness["status"]=="positive_material_overlap"
                         else "unresolved", midpoint_cad=witness)]
        rows = []
        for pair in pairs:
            leaves = screen(pair,0.,1.,0)
            statuses = {r["status"] for r in leaves}
            status = ("witnessed_overlap" if "witnessed_overlap" in statuses else
                      "unresolved" if "unresolved" in statuses else "certified")
            rows.append(dict(pair=pair,status=status,leaves=leaves))
        intervals[tick] = dict(tick=tick,site=sum(j<=tick for j in joins),pairs=rows)
    ordered = [intervals[i] for i in range(280)]
    counts = Counter(row["status"] for entry in ordered for row in entry["pairs"])
    return dict(schema="daedalus.vertical_wall_interval_clearance.v1",
                sources={FINAL_PATH.name:PARENT,HOLD_PATH.name:HOLD_SHA,
                         prefix.ARCHIVE.name:PREFIX_SHA},
                task=final["task"],design_sha256=final["properties"]["design_sha256"],model_sha256=final["model_sha256"],
                trace_sha256=hashes,q_states_sha256=prefix.timing.digest(states.tolist()),start_ticks=joins,
                control_hz=32,max_depth=MAX_DEPTH,cad_pose_budget=CAD_BUDGET,cad_poses_used=len(cad),
                pair_interval_counts={k:counts[k] for k in ("certified","witnessed_overlap","unresolved")},intervals=ordered,
                scope="Joint-linear interpolation of saved controller states; ten nonadjacent rigid stock solids")


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
