"""Bound sphere clearance using feasible points and separating planes."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize

from scripts.workcell_probe_slew import scan, trace

PARENT = "fa246c49ab777296e648c77886db26d100fe6fba4d9591314c4939f7395ae2d5"


def pair(a, b, tri, error):
    # Optimize a candidate direction only. Both bounds are checked independently.
    basis = np.array([tri[1]-tri[0],tri[2]-tri[0],a-b])

    def objective(x):
        delta = tri[0]-a+x@basis
        residual = delta-np.clip(delta,-error,error)
        return .5*(residual@residual), basis@residual

    fit = minimize(objective,[1/3,1/3,.5],jac=True,bounds=[(0,1)]*3,method="SLSQP",
                   constraints=dict(type="ineq",fun=lambda x:1-x[0]-x[1]),
                   options=dict(ftol=1e-12,maxiter=80))
    u,v,t = np.clip(fit.x,0,1)
    weights = np.array([max(0.,1-u-v),u,v])
    weights /= weights.sum()
    center = a+t*(b-a)
    shift = np.clip(weights@tri-center,-error,error)
    delta = weights@tri-center-shift
    distance = np.linalg.norm(delta)
    normal = delta/max(distance,1e-14)
    lower = (tri@normal).min()-max(a@normal,b@normal)-abs(normal)@error
    return dict(lower_mm=float(max(0.,lower)-scan.RADIUS-1e-9),
                upper_mm=float(distance-scan.RADIUS+1e-9), normal=normal.tolist(),
                fraction=float(t),weights=weights.tolist(),shift_mm=shift.tolist())


def refine(centers, triangles, error, cap=.05):
    lo,hi = triangles.min(1),triangles.max(1)
    lower, witness, count = cap,None,0
    for i,(a,b) in enumerate(zip(centers,centers[1:])):
        delta = np.maximum(lo-np.maximum(a,b),np.minimum(a,b)-hi)-error
        gaps = np.linalg.norm(np.maximum(delta,0),axis=1)-scan.RADIUS
        for j in np.flatnonzero(gaps <= cap+1e-6):
            result = pair(a,b,triangles[j],error)
            count += 1
            lower = min(lower,result["lower_mm"])
            if witness is None or result["upper_mm"] < witness["upper_mm"]:
                witness = dict(segment=i,triangle=int(j),**result)
    status = "clear" if lower>0 else "possible_contact" if witness and witness["upper_mm"]<0 else "unresolved"
    return dict(lower_mm=lower,status=status,candidates=count,witness=witness)


def study(export):
    prior = scan.archive("workcell-web-400-probe-slew.json",PARENT)
    tri = scan.scene(export,prior["sha256"]["export"])*1000
    error = np.array(prior["xyz_error_mm"])
    cases = []
    for c in prior["cases"]:
        if c["geometry"]["export"]["status"] != "unresolved":
            continue
        length,tick = c["ramp_mm"],c["omitted_tick"]
        x = scan.NODES if tick is None else np.delete(scan.NODES,tick)
        y = scan.profile(x,length,{30:scan.QUINTIC,35:scan.SEPTIC}[length])
        path = trace(x,y,c["rate_mm_s"])
        centers = np.column_stack((path[:,0],783.6+path[:,1],np.full(len(path),85)))
        cases.append(dict(ramp_mm=length,omitted_tick=tick,rate_mm_s=c["rate_mm_s"],
                          **refine(centers,tri,error)))
    return dict(schema="daedalus.probe_refine.v1",parent_sha256=PARENT,cases=cases,
                scope="WEB 400 export only. Separating projections give lower bounds. "
                "Feasible triangle and registered segment points give upper bounds. "
                "Broad phase caps the lower bound at 0.05 mm.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
