"""Follow the right support through a turn at the archived +9 mm platen shift."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.check_force_channels import scaled_forces
from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG


def schedules(right,step):
    """Resample one turn at every grid-aligned start with two ticks of readback error."""
    # Each scheduled observation may land independently up to two ticks away.
    safe = np.minimum.reduce([np.roll(right,i) for i in range(-2,3)])
    rows = []
    for pitch in (.5,1,2,2.5,3,4,5,10):
        stride = round(pitch/step)
        peaks = right.reshape(-1,stride).max(axis=0)
        protected = safe.reshape(-1,stride).max(axis=0)
        rows.append(dict(pitch_deg=pitch,observations=len(right)//stride,starts=stride,
                         misses=int((peaks<=.5).sum()),possible_misses=int((protected<=.5).sum()),
                         worst_start_offset_deg=int(peaks.argmin())*step,lowest_peak=peaks.min()))
    return rows


def confirmation_counts(loads,step):
    """Missed majority alarms for one to three consecutive readings, including wrap."""
    right = loads[:,2]
    others = loads[:,:2].sum(axis=1)
    rows = []
    for error in (0.,.005,.01):
        # A common adverse calibration is attainable throughout the whole turn.
        high = right*(1-error)>others*(1+error)
        protected = np.logical_and.reduce([np.roll(high,i) for i in range(-2,3)])
        counts = []
        for pitch in (.5,1,1.5,2,2.5,3):
            stride = round(pitch/step)
            hit = protected.reshape(-1,stride)
            run = hit.copy()
            misses = []
            for lag in range(3):
                run &= np.roll(hit,lag,axis=0)
                misses.append(int((~run.any(axis=0)).sum()))
            counts.append(dict(pitch_deg=pitch,starts=stride,misses=misses))
        rows.append(dict(gain_error=error,protected_ticks=int(protected.sum()),counts=counts))
    return rows


def angular_average(loads,half_ticks):
    """Centered trapezoidal average on a periodic, evenly spaced angle grid."""
    if half_ticks==0:
        return loads
    result = (np.roll(loads,half_ticks,axis=0)+np.roll(loads,-half_ticks,axis=0))/2
    for shift in range(1-half_ticks,half_ticks):
        result += np.roll(loads,shift,axis=0)
    return result/(2*half_ticks)


def averaging_counts(loads,step):
    rows = []
    for width in (0.,.5,1.,1.5,2.,2.5,3.,4.,5.):
        smoothed = angular_average(loads,round(width/(2*step)))
        adverse = confirmation_counts(smoothed,step)[-1]
        rows.append(dict(width_deg=width,peak=smoothed[:,2].max(),
                         majority_ticks=int((smoothed[:,2]>.5).sum()),
                         protected_ticks=adverse["protected_ticks"],
                         misses_at_half_degree=adverse["counts"][0]["misses"]))
    return rows


def periodic_response(loads,decay):
    """Steady-state exponential readout with one held input per tick."""
    if not 0 <= decay < 1:
        raise ValueError("Decay must lie in [0, 1)")
    weights = decay**np.arange(len(loads))
    previous = weights @ loads[::-1] / weights.sum()
    result = np.empty_like(loads,dtype=float)
    for i,load in enumerate(loads):
        previous = decay*previous+(1-decay)*load
        result[i] = previous
    return result


def lag_counts(loads,step):
    rows = []
    for direction in (1,-1):
        ordered = loads[::direction]
        for tau in (0.,.25,.5,1.,2.,4.):
            trace = periodic_response(ordered,np.exp(-step/tau) if tau else 0.)
            adverse = confirmation_counts(trace,step)[-1]
            shift = int(trace[:,2].argmax()-ordered[:,2].argmax())
            n = len(trace)
            rows.append(dict(direction=direction,time_constant_deg=tau,
                             peak=trace[:,2].max(),peak_shift_along_travel_deg=((shift+n//2)%n-n//2)*step,
                             protected_ticks=adverse["protected_ticks"],
                             misses_at_half_degree=adverse["counts"][0]["misses"]))
    return rows


def study(data,*,schedule=False,confirmation=False,averaging=False,lag=False):
    schedule = schedule or averaging or lag
    schedule = schedule or confirmation
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    prior = read("platen-offset-13")
    case = prior["largest_change"]
    center,origin = prior["center"],prior["angle_deg"]
    dx = case["shift_mm"]
    plan,hulls,hashes = map(read,("phase-readback","roller-hulls","stiffness"))
    axes = np.array(read("roller-width")["axes_xy_m"])*1000
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    offsets = np.array(base)+[case["phase_deg"][0],0,case["phase_deg"][1]]
    settings = plan["settings"]
    step = .05 if schedule else .25
    angles = origin+np.arange(0,360,step)
    report = dict(job=prior["job"],center=center,shift_mm=dx,phase_deg=case["phase_deg"],
                  origin_deg=origin,step_deg=step,count=len(angles))
    for key,label in (("source","source"),("decoded","web")):
        if hulls[key]["sha256"]!=hashes[key]["sha256"]:
            raise ValueError("Changed profile set")
        profiles = [np.asarray(p) for p in hulls[key]["xy_mm"]]
        # A centered inscribed disk bounds the middle crown at every angle.
        span = HALF_LENGTH*1000+abs(dx)
        inner = -ConvexHull(profiles[center]).equations[:,-1].max()
        floor = inner-settings["travel_mm"]/settings["stiffness_ratios"][1]-span*np.tan(np.deg2rad(MAX_PITCH_DEG))
        tops = []
        for i in (center-2,center+2):
            x,y = axes[i]-axes[center]
            radius = np.linalg.norm(profiles[i],axis=1).max()
            tops.append(y+np.sqrt(max(0,radius**2-max(0,abs(x)-span)**2)))
        if floor<=max(tops):
            raise ValueError("Adjacent support may contact platen")
        def forces(angle):
            lanes = []
            for i,t in enumerate(np.deg2rad(angle+offsets),center-1):
                c,s = np.cos(t),np.sin(t)
                lanes.append(profiles[i] @ [[c,s],[-s,c]]+axes[i]-axes[center]-[dx,0])
            return scaled_forces(lanes,settings,1.)
        loads = np.array([forces(t) for t in angles])
        np.testing.assert_allclose(loads[0],case[label],rtol=0,atol=1e-9)
        right = loads[:,2]
        peak = right.argmax()
        edges = []
        for i in np.flatnonzero((right>.5)!=np.roll(right>.5,-1)):
            lo,hi = angles[i],angles[i]+step
            for _ in range(16):
                mid = (lo+hi)/2
                if (forces(mid)[2]>.5)==(right[i]>.5):
                    lo = mid
                else:
                    hi = mid
            edges.append(dict(entering=bool(right[i]<=.5),bracket_deg=[lo%360,hi%360],
                              right_share=[forces(lo)[2],forces(hi)[2]]))
        report[label] = dict(adjacent_gap_lower_mm=floor-max(tops),majority_count=int((right>.5).sum()),
                             peak_deg=angles[peak]%360,peak_loads=loads[peak].tolist(),transitions=edges)
        if lag:
            report[label]["lag"] = lag_counts(loads,step)
        if averaging:
            report[label]["averaging"] = averaging_counts(loads,step)
        if confirmation:
            report[label]["confirmation"] = confirmation_counts(loads,step)
            report[label]["maximum_favorable_share"] = (right*1.01/(right*1.01+.99*loads[:,:2].sum(axis=1))).max()
    if schedule:
        report["readback_error_deg"] = 2*step
        report["web"]["schedules"] = schedules(right,step)
    return report


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule",action="store_true",help="Check inspection pitches on a 0.05 degree grid")
    parser.add_argument("--confirmation",action="store_true",help="Require consecutive hits under gain and angular errors")
    parser.add_argument("--lag",action="store_true",help="Compare causal readout in both rotation directions")
    parser.add_argument("--averaging",action="store_true",help="Check centered angular averaging before the majority test")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
