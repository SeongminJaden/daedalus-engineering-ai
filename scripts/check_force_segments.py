"""Continuous applied load at a fixed job 400 encoder code."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from scripts.check_force_channels import force_grid, minimum_error
from scripts.measure_platen_compliance import reactions


def segment(lanes, settings, scales):
    """Certify a single three-contact branch between the two load limits."""
    endpoints = []
    vertices = []
    for scale in scales:
        r = reactions(lanes, scale*settings["travel_mm"],
                      stiffness_ratios=settings["stiffness_ratios"])
        slope = np.tan(np.radians(r["pitch_deg"]))
        ids = []
        for lane in lanes:
            projection = lane[:,1] - slope*lane[:,0]
            # Match the reaction solver's tie tolerance. A common facet
            # admits interpolation of the endpoint contact force splits.
            active = np.flatnonzero(projection >= projection.max()-1e-10)
            ids.append(tuple(active))
        vertices.append(ids)
        endpoints.append(scale*np.array(r["shares"]))
    if vertices[0] != vertices[1] or np.min(endpoints) <= 0:
        raise ValueError("Contact change inside load range")
    return endpoints


def closest(a,b,common=0.):
    """Minimize half the maximum force difference over two line segments."""
    delta = a[0]-b[0]
    slopes = np.column_stack((a[1]-a[0], b[0]-b[1]))
    if not 0 <= common < 1:
        raise ValueError("Expected a common fraction in [0,1)")
    # The two hypothetical readings may have different zero offsets.
    # Their difference is b. Independent channel errors cover the residual.
    signed = np.column_stack((slopes,np.ones(3)))
    constraints = np.column_stack((np.vstack((signed,-signed)), -2*(1-common)*np.ones(6)))
    constraints = np.vstack((constraints,[0,0,1,-2*common],[0,0,-1,-2*common]))
    lp = linprog([0,0,0,1],constraints,np.r_[-delta,delta,0,0],
                 bounds=[(0,1),(0,1),(None,None),(0,None)],
                 options={"primal_feasibility_tolerance":1e-10})
    if not lp.success:
        raise ValueError(lp.message)
    return lp.x[[0,1,3]]


def measure(data, window=None):
    ref = json.loads((data / "workcell-web-400-force-scale.json").read_text())
    if window is None:
        window = ref["command_deg"], ref["code_deg"]
    limits = (.998,1.002)
    prior, ticks, grids = force_grid(data, limits, window, evaluate=segment)
    return compare(prior,ticks,grids,window,limits)


def precision(data):
    archive = json.loads((data / "workcell-web-400-force-upper.json").read_text())
    ref = min(archive,key=lambda r:r["error"])
    window = ref["command_deg"],ref["code_deg"]
    limits = ref["load_limits"]
    prior,ticks,grids = force_grid(data,limits,window,evaluate=segment)
    rows = []
    for radius in range(5):
        mask = abs(ticks[0]-round(1000*window[1])) <= radius
        subset = {k:v[:,:,mask] for k,v in grids.items()}
        rows.append(dict(radius_mdeg=radius,**compare(prior,ticks[:,mask],subset,window,limits)))
    np.testing.assert_allclose(rows[-1]["error"],ref["error"],atol=1e-10,rtol=0)
    return rows


def offsets(data):
    ref = json.loads((data / "workcell-web-400-force-precision.json").read_text())[-1]
    window = ref["command_deg"],ref["code_deg"]
    limits = ref["load_limits"]
    prior,ticks,grids = force_grid(data,limits,window,evaluate=segment)
    return [dict(common_fraction=f,**compare(prior,ticks,grids,window,limits,f))
            for f in (0.,.01,.05,.10,.25,.50,.75)]


def differential(data,*,matched=False):
    ref = json.loads((data / "workcell-web-400-force-upper.json").read_text())
    best = min(ref,key=lambda row:row["error"])
    window = best["command_deg"],best["code_deg"]
    limits = best["load_limits"]
    prior,ticks,grids = force_grid(data,limits,window,evaluate=segment)
    if matched:
        nominal = {k:np.repeat(v.mean(axis=-2,keepdims=True),2,axis=-2) for k,v in grids.items()}
        rows = [dict(contrast=mode,matched=rule,
                     **compare(prior,ticks,grids,window,limits,contrast=mode,matched=rule))
                for rule in ("phase","phase_and_angle") for mode in ("outer","all")]
        rows.extend(dict(contrast=mode,matched="nominal",
                         **compare(prior,ticks,nominal,window,(1.,1.),contrast=mode,matched="phase_and_angle"))
                    for mode in ("outer","all"))
        return rows
    return [dict(contrast=mode,**compare(prior,ticks,grids,window,limits,contrast=mode))
            for mode in ("outer","all")]


def contrasts(forces,mode):
    # The half-difference has the same worst error bound as one channel.
    if mode == "outer":
        return np.repeat((forces[...,0:1]-forces[...,2:3])/2,3,axis=-1)
    if mode == "all":
        return (forces-np.roll(forces,-1,axis=-1))/2
    raise ValueError("Unknown contrast")


def compare(prior,ticks,grids,window,limits,common=0.,*,contrast=None,matched=None):
    source, web = [grids[key].reshape(-1,2,3) for key in ("source","decoded")]
    raw_source,raw_web = source,web
    if contrast is not None:
        source,web = contrasts(source,contrast),contrasts(web,contrast)
    if matched:
        upper = np.max(abs(source[:,0]-web[:,0]),axis=1).min()/(2*(1-common))
    else:
        upper = minimum_error(source[:,0],web[:,0])["error"]/(1-common)
    lo, hi = web.min(axis=1), web.max(axis=1)
    best, count = np.inf, 0
    width = {None:len(web),"phase":ticks.size,"phase_and_angle":1}[matched]
    for i,a in enumerate(source):
        start = i//width*width
        group = slice(start,start+width)
        gap = np.maximum(lo[group]-a.max(axis=0), a.min(axis=0)-hi[group])
        for j in start + np.flatnonzero(gap.max(axis=1) <= 2*upper+1e-10):
            count += 1
            u,v,error = closest(a,web[j],common)
            if error < best:
                best = error
                def witness(k,t,ends):
                    phase, pos = divmod(int(k), ticks.size)
                    return dict(phase=phase, angle_deg=ticks[0,pos]/1000,
                                load_ratio=limits[0]+t*(limits[1]-limits[0]),
                                forces=((1-t)*ends[0]+t*ends[1]).tolist())
                pair = dict(source=witness(i,u,raw_source[i]), web=witness(j,v,raw_web[j]))
    return dict(job=prior["job"], center=prior["center"], command_deg=window[0],
                code_deg=window[1], load_limits=limits, segments_per_profile=len(source),
                candidate_pairs=count, error=best, channel_error=prior["channel_error"], **pair)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--matched",action="store_true",help="Match neighboring phases in the differential study")
    group.add_argument("--differential",action="store_true",help="Discard arbitrary common force zero offsets")
    group.add_argument("--offsets",action="store_true",help="Split force uncertainty into shared and independent components")
    group.add_argument("--precision",action="store_true",help="Narrow the angle interval compatible with a single reading")
    group.add_argument("--upper",action="store_true",help="Finish the upper half of the 22.670 degree command window")
    group.add_argument("--adjacent",action="store_true",help="Compare neighboring codes and the clipped command window")
    data = Path("docs/physical_ai")
    windows = [(22.670,22.670),(22.670,22.680),(22.650,22.675)]
    args = parser.parse_args()
    if args.upper:
        windows = [(22.670,code) for code in (22.685,22.690,22.695)]
    if args.matched:
        result = differential(data,matched=True)
    elif args.differential:
        result = differential(data)
    elif args.offsets:
        result = offsets(data)
    elif args.precision:
        result = precision(data)
    else:
        result = [measure(data,w) for w in windows] if args.adjacent or args.upper else measure(data)
    print(json.dumps(result, indent=2, allow_nan=False))
