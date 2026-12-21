"""Bound linear interpolation error for two registered sphere inspection paths."""
import json

import numpy as np

from scripts.workcell_probe_septic import QUINTIC, SEPTIC, metrics, ramps

PARENT = "6c38b31de180dd84a66839fdcfdb86de3050b948a035c93cb00109b07f07a76e"


def profile(x, length, p):
    return .25*p(np.clip(np.minimum(1+(x-540)/length,1+(610-x)/length),0.,1.))


def maximum(length, p, pitch):
    nodes = np.r_[np.arange(25.,1125.,pitch),1125.]
    return maximum_nodes(length,p,nodes)


def maximum_nodes(length,p,nodes):
    values = profile(nodes,length,p)
    errors = []
    for origin,sign in ((540-length,1),(610+length,-1)):
        ts = (nodes-origin)*sign/length
        for i in np.flatnonzero((np.maximum(ts[:-1],ts[1:])>0)&(np.minimum(ts[:-1],ts[1:])<1)):
            a,b = sorted(ts[i:i+2])
            slope = (values[i+1]-values[i])/(ts[i+1]-ts[i])
            # On the flat pieces the error is linear, so the join suffices.
            lo,hi = max(0.,a),min(1.,b)
            roots = (.25*p.deriv()-slope).roots()
            for t in [lo,hi]+[z.real for z in roots if abs(z.imag)<1e-9 and lo<z.real<hi]:
                error = values[i]+slope*(t-ts[i])-.25*p(t)
                errors.append((float(abs(error)),float(origin+sign*t*length)))
    return max(errors)


def study():
    retimed = ramps.archive("workcell-web-400-probe-retime.json",PARENT)
    matched = ramps.archive("workcell-web-400-probe-septic.json",retimed["parent_sha256"])
    prior = ramps.archive("workcell-web-400-probe-ramps.json",matched["parent_sha256"])
    controls = [(30,QUINTIC,prior["cases"][0]["lower_mm"]),
                (35,SEPTIC,retimed["cases"][0]["bounds_mm"])]
    cases = []
    for length,p,bounds in controls:
        for speed in (125,250,500):
            accel = metrics(p,.25,length/speed)["acceleration_mm_s2"]
            for hz in (48,192):
                peak,x = maximum(length,p,speed/hz)
                limit = accel/(8*hz**2)
                if peak>limit+1e-10:
                    raise ValueError("Interpolation bound exceeded")
                cases.append(dict(ramp_mm=length,hz=hz,speed_mm_s=speed,
                    aligned_max_mm=peak,aligned_x_mm=x,any_phase_bound_mm=limit,
                    clearance_lower_mm={key:min(v)-limit for key,v in bounds.items()}))
    return dict(schema="daedalus.probe_interpolation.v1",parent_sha256=PARENT,cases=cases,
                scope="Linear interpolation of Y at constant X speed. Aligned clock starts at "
                "X=25 mm. Any phase assumes endpoints included, no missed ticks or tracking error. "
                "Subtract the interpolation bound from registered sphere clearance.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
