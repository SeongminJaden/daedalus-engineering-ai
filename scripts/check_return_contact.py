"""Continuous underside interference on the seventh return leg of job 400."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import center, swept_peak
from scripts.check_field_travel import rest_time


def contact_intervals(triangles,start,end,*,half=4.,height=.25):
    """Union of normalized travel intervals with surface at or above the underside."""
    intervals = []
    for tri in triangles[triangles[:,:,1].max(axis=1)>=height]:
        points = []
        a = tri[-1]
        for b in tri:
            if (a[1]>=height)!=(b[1]>=height):
                points.append(a+(b-a)*((height-a[1])/(b[1]-a[1])))
            if b[1]>=height:
                points.append(b)
            a = b
        poly = np.array(points)[:,[0,2]]
        # Separating axes of the clipped polygon and the translating square.
        edges = poly-np.roll(poly,1,axis=0)
        axes = np.vstack((np.eye(2),edges[:,::-1]*[-1,1]))
        lo,hi = 0.,1.
        for axis in axes:
            p = (poly-start)@axis
            radius = half*np.abs(axis).sum()
            speed = (end-start)@axis
            left,right = p.min()-radius,p.max()+radius
            if speed==0:
                if left>0 or right<0:
                    hi = -1.
                    break
            else:
                first,last = sorted((left/speed,right/speed))
                lo,hi = max(lo,first),min(hi,last)
            if lo>hi:
                break
        if lo<=hi:
            intervals.append((lo,hi))
    merged = []
    for lo,hi in sorted(intervals):
        if merged and lo<=merged[-1][1]+1e-12:
            merged[-1][1] = max(hi,merged[-1][1])
        else:
            merged.append([lo,hi])
    return merged


def lift_profile(triangles,start,end,segments,slope=None,reserve_um=100):
    """Bound the required lift on each segment by its highest swept point."""
    points = np.linspace(start,end,segments+1)
    step_mm = np.linalg.norm(end-start)/segments
    gaps = np.array([250-1000*swept_peak(triangles,a,b) for a,b in zip(points,points[1:])])
    required = np.maximum(0,np.ceil(reserve_um-gaps))
    # Each endpoint covers both adjacent segments, including between-node peaks.
    nodes = np.maximum(np.r_[0,required],np.r_[required,0])
    if slope is not None:
        limit = slope*step_mm
        for view in (nodes,nodes[::-1]):
            for i in range(1,len(view)):
                view[i] = max(view[i],view[i-1]-limit)
    low = np.minimum(nodes[:-1],nodes[1:])
    return dict(segments=segments,reserve_um=reserve_um,slope_limit_um_mm=slope,
                lift_um=nodes.tolist(),mean_um=float(np.mean((nodes[:-1]+nodes[1:])/2)),
                internal_vertical_travel_um=float(np.abs(np.diff(nodes)).sum()),
                lower_gap_um=float((gaps+low).min()))


def transition_cost(profile,length,endpoints,speed,acceleration,z_speed,z_acceleration):
    """Stop at slope changes. Both axes follow the same normalized progress."""
    nodes = np.asarray(profile["lift_um"])
    dz = np.diff(nodes)
    breaks = [0,*(np.flatnonzero(np.abs(np.diff(dz))>1e-9)+1),len(dz)]
    travel = 0.
    for i,j in zip(breaks,breaks[1:]):
        dx = length*(j-i)/len(dz)
        slope = abs(nodes[j]-nodes[i])/1000/dx
        v = min(speed,z_speed/slope) if slope else speed
        a = min(acceleration,z_acceleration/slope) if slope else acceleration
        travel += rest_time(dx,v,a)
    changes = np.abs(nodes[[0,-1]]-endpoints)
    entry,exit_time = [rest_time(d/1000,z_speed,z_acceleration) for d in changes]
    return dict(segments=profile["segments"],slope_limit_um_mm=profile["slope_limit_um_mm"],
                straight_runs=len(breaks)-1,entry_ms=1000*entry,return_ms=1000*travel,
                exit_ms=1000*exit_time,total_ms=1000*(entry+travel+exit_time),
                vertical_travel_um=float(changes.sum()+np.abs(dz).sum()))


def reach_time(x,distance,speed,acceleration):
    """Inverse of the symmetric rest-to-rest position law."""
    if not 0<=x<=distance:
        raise ValueError("Position outside the move")
    near = min(x,distance-x)
    ramp = speed**2/(2*acceleration)
    t = math.sqrt(2*near/acceleration) if near<=ramp else (near+ramp)/speed
    return t if x<=distance/2 else rest_time(distance,speed,acceleration)-t


def position(t,distance,speed,acceleration):
    total = rest_time(distance,speed,acceleration)
    near = max(0,min(t,total-t))
    x = .5*acceleration*near**2 if near<=speed/acceleration else speed*(near-speed/(2*acceleration))
    return x if t<=total/2 else distance-x


def overlap_cost(gaps,length,endpoints,speed,acceleration,z_speed,z_acceleration):
    """Overlap vertical transitions with uninterrupted planar travel."""
    planar = rest_time(length,speed,acceleration)
    required = np.maximum(0,100-np.asarray(gaps))
    peak = max(*endpoints,math.ceil(required.max()))
    times = np.array([reach_time(x,length,speed,acceleration)
                      for x in np.linspace(0,length,len(gaps)+1)])
    vertical = z_speed,z_acceleration
    durations = [rest_time((peak-h)/1000,*vertical) for h in endpoints]
    if sum(durations)>planar:
        raise ValueError("Insufficient planar duration for independent vertical ramps")
    # At the left boundary the rising ramp must already cover the entire
    # interval. Apply the same test backwards to the falling ramp.
    bounds = []
    delays = []
    for base,order in zip(endpoints,(1,-1)):
        distance = (peak-base)/1000
        elapsed = times[:-1] if order==1 else planar-times[1:][::-1]
        needs = [reach_time(max(0,h-base)/1000,distance,*vertical) for h in required[::order]]
        delay = math.ceil(1000*max(0,max(needs-elapsed)))
        delays.append(delay)
        heights = [base+1000*position(t+delay/1000,distance,*vertical) for t in elapsed]
        bounds.append(heights[::order])
    lower = np.min(gaps+np.minimum(*bounds))
    if lower<100-1e-8:
        raise ValueError("Return violates the clearance reserve")
    return dict(segments=len(gaps),peak_um=peak,lead_ms=delays[0],tail_ms=delays[1],
                planar_ms=1000*planar,total_ms=1000*planar+sum(delays),lower_gap_um=lower)


def phase_study(gaps,stationary,length,endpoints,plan,limits,*,tracking=False):
    """Bound a constant vertical phase shift. Positive means vertical motion starts late."""
    distances = np.linspace(0,length,len(stationary))
    t = np.array([reach_time(x,length,limits["speed"],limits["acceleration"]) for x in distances])
    peak = plan["peak_um"]
    vertical = limits["z_speed"],limits["z_acceleration"]

    def evaluate(shift,lead,tail):
        up = t+(plan["lead_ms"]+lead-shift)/1000
        down = t[-1]-t+(plan["tail_ms"]+tail+shift)/1000
        heights = [np.array([base+1000*position(x,(peak-base)/1000,*vertical) for x in times])
                   for base,times in zip(endpoints,(up,down))]
        # The minimum of rising and falling ramps has no interior minimum.
        lift = np.minimum(*heights)
        samples = stationary+lift
        i = int(np.argmin(samples))
        return dict(shift_ms=shift,lower_um=float(min(gaps+np.minimum(lift[:-1],lift[1:]))),
                    sampled_um=float(samples[i]),sample_mm=float(distances[i]))

    if tracking:
        # The position error is a downward displacement anywhere on the path.
        # A constant command bias translates both ramps and their endpoints.
        error_ms,loss_um = 5,50
        rows = []
        for lead in range(error_ms+1):
            for tail in range(error_ms+1):
                lower = min(evaluate(e,lead,tail)["lower_um"] for e in (-error_ms,error_ms))-loss_um
                bias = max(0,math.ceil(100-lower))
                rows.append(dict(lead_pad_ms=lead,tail_pad_ms=tail,uniform_bias_um=bias,
                                 lower_before_bias_um=lower,lower_um=lower+bias,
                                 endpoint_lift_um=(endpoints+bias).tolist(),peak_um=peak+bias,
                                 scheduled_ms=plan["total_ms"]+lead+tail))
        # Report one best bound per duration and discard slower, no-lower peaks.
        frontier = []
        for row in sorted(rows,key=lambda r:(r["scheduled_ms"],r["peak_um"],-r["lower_um"])):
            if not frontier or row["peak_um"]<frontier[-1]["peak_um"]:
                frontier.append(row)
        return dict(check_intervals=len(gaps),phase_error_ms=error_ms,vertical_loss_um=loss_um,
                    combinations=len(rows),nominal=plan,frontier=frontier)

    cases = []
    for error in (0,1,2,5,10,20,40):
        extremes = sorted({-error,error})
        raw = [evaluate(x,0,0) for x in extremes]
        # At any position one of the two extreme shifts gives the lowest lift.
        pad = 0
        while min(evaluate(x,pad,pad)["lower_um"] for x in extremes)<100-1e-8:
            pad += 1
            if pad>error:
                raise ValueError("Symmetric padding failed to recover the nominal bound")
        cases.append(dict(error_ms=error,unprotected=raw,pad_each_ms=pad,
                          protected_lower_um=min(evaluate(x,pad,pad)["lower_um"] for x in extremes),
                          scheduled_ms=plan["total_ms"]+2*pad))
    return dict(check_intervals=len(gaps),nominal=plan,cases=cases)


def handoff_cost(triangles,previous,start,end,tracking,limits,settle_ms,exposure_ms):
    """Compare the same entry and home heights for each return schedule."""
    def gap(a,b):
        return 250-1000*swept_peak(triangles,a,b)

    def vertical(delta):
        return 1000*rest_time(abs(delta)/1000,limits["z_speed"],limits["z_acceleration"])

    loss = tracking["vertical_loss_um"]
    incoming = gap(previous,start)
    entry = max(0,math.ceil(100+loss-incoming))
    home = max(0,math.ceil(100+loss-gap(end,end)))
    distance = np.linalg.norm(start-previous)
    approach_ms = 1000*rest_time(distance,limits["speed"],limits["acceleration"])
    rows = []
    for plan in tracking["frontier"]:
        first,last = plan["endpoint_lift_um"]
        stationary = min(gap(start,start)+min(first,entry),gap(end,end)+min(last,home))-loss
        lower = min(incoming+entry-loss,stationary,plan["lower_um"])
        if lower<100:
            raise ValueError("Insufficient clearance at the handoff")
        before,after = vertical(entry-first),vertical(last-home)
        # Hold the final exposure clear of early lift and wait out late lowering.
        guard = tracking["phase_error_ms"] if plan["peak_um"] else 0
        total = approach_ms+before+settle_ms+exposure_ms+2*guard+plan["scheduled_ms"]+after
        rows.append(dict(peak_um=plan["peak_um"],handoff_ms=before,home_reset_ms=after,
                         phase_guard_each_ms=guard,return_ms=plan["scheduled_ms"],
                         total_ms=total,lower_um=lower))
    return dict(entry_lift_um=entry,home_lift_um=home,incoming_gap_um=incoming,
                approach_mm=distance,approach_ms=approach_ms,settle_ms=settle_ms,
                exposure_ms=exposure_ms,cases=rows)


def study(root,data,*,lift=False,timing=False,overlap=False,phase=False,tracking=False,handoff=False):
    tracking = tracking or handoff
    phase = phase or tracking
    prior = json.loads((data/"workcell-web-400-dropout-clearance.json").read_text())
    raw = (data/"workcell-web-400-dropout-travel.json").read_bytes()
    route = json.loads(raw)
    limits = dict(speed=route["speed_mm_s"],acceleration=route["acceleration_mm_s2"],
                  z_speed=10,z_acceleration=100)
    if hashlib.sha256(raw).hexdigest()!=prior["route_sha256"]:
        raise ValueError("Route archive changed")
    plans = [c for c in route["cases"] if c["plan"]=="reallocated"]
    if len(plans)!=2 or any(len(c["stops"])!=7 for c in plans):
        raise ValueError("Expected both seven-stop schedules")
    start, = {center(c["stops"][-1]["angle_deg"],c["stops"][-1]["offset_um"]) for c in plans}
    start,end = np.array(start),np.array(center(0,0))
    length = np.linalg.norm(end-start)
    if handoff:
        if any([s["angle_deg"] for s in c["stops"][-2:]]!=[90,90] for c in plans):
            raise ValueError("Expected zero roll change on final approach")
        previous, = {center(90,c["stops"][-2]["offset_um"]) for c in plans}
        settle, = {c["settle_ms"] for c in plans}
        exposures, = {c["stops"][-1]["exposures"] for c in plans}
    results = {}
    for filename,digest in prior["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh archive changed")
        scene = trimesh.load_scene(path,process=False).dump()
        # Tray 2, bushing 8, in world millimetres.
        triangles = np.concatenate([m.triangles for m in scene])*1000-[670,787,-690]
        xz = triangles[:,:,[0,2]]
        path_points = np.array([previous,start,end] if handoff else [start,end])
        keep = ((xz.min(axis=1)<=path_points.max(axis=0)+4)&
                (xz.max(axis=1)>=path_points.min(axis=0)-4)).all(axis=1)
        local = triangles[keep]
        if overlap or phase:
            ends = [250-1000*swept_peak(local,p,p) for p in (start,end)]
            endpoints = np.maximum(0,np.ceil(100-np.array(ends)))
            points = np.linspace(start,end,1025 if phase else 257)
            gaps = np.array([250-1000*swept_peak(local,a,b) for a,b in zip(points,points[1:])])
            costs = [overlap_cost(gaps.reshape(n,-1).min(axis=1),length,endpoints,**limits)
                     for n in (16,64,256)]
            if phase:
                stationary = np.array([250-1000*swept_peak(local,p,p) for p in points])
                results[filename] = phase_study(gaps,stationary,length,endpoints,costs[-1],limits,tracking=tracking)
                if handoff:
                    results[filename] = handoff_cost(local,previous,start,end,results[filename],
                                                     limits,settle,exposures*route["exposure_ms"])
                continue
            results[filename] = dict(endpoint_lift_um=endpoints.tolist(),
                                     limits_mm_s_and_mm_s2=limits,costs=costs)
            continue
        if lift or timing:
            profiles = [lift_profile(local,start,end,n,slope)
                        for n,slope in ((1,None),(16,None),(16,10),(32,10))]
            results[filename] = profiles
            if timing:
                gaps = [250-1000*swept_peak(local,p,p) for p in (start,end)]
                endpoints = np.maximum(0,np.ceil(100-np.array(gaps)))
                costs = [transition_cost(r,length,endpoints,**limits) for r in profiles]
                results[filename] = dict(endpoint_gap_um=gaps,endpoint_lift_um=endpoints.tolist(),
                                         limits_mm_s_and_mm_s2=limits,costs=costs)
            continue
        intervals = contact_intervals(local,start,end)
        fraction = sum(b-a for a,b in intervals)
        results[filename] = dict(intervals_mm=(np.array(intervals)*length).tolist(),
                                 contact_mm=fraction*length,percent=100*fraction,
                                 min_gap_um=round(250-1000*swept_peak(local,start,end),6))
    return dict(target="bushing-2-8",sha256=prior["sha256"],route_sha256=prior["route_sha256"],
                start_xz_mm=start.tolist(),end_xz_mm=end.tolist(),length_mm=length,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--handoff",action="store_true",help="Include final approach, exposure and home reset")
    mode.add_argument("--tracking",action="store_true",help="Combine phase and vertical tracking errors")
    mode.add_argument("--phase",action="store_true",help="Bound vertical timing errors on the return")
    mode.add_argument("--overlap",action="store_true",help="Overlap vertical and planar travel")
    mode.add_argument("--timing",action="store_true",help="Include endpoint transitions and slope changes")
    mode.add_argument("--lift",action="store_true",help="Compare fixed and local lift for a 100 µm reserve")
    args = parser.parse_args()
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),lift=args.lift,timing=args.timing,overlap=args.overlap,phase=args.phase,tracking=args.tracking,handoff=args.handoff),
                     indent=2,allow_nan=False))
