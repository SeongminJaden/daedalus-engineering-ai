"""Compare matched monotone quintic and seventh-degree probe lifts."""
import argparse
import json
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial

from scripts import workcell_probe_ramps as ramps

PARENT = "85e90b4adcb1f44d98b8ad27c0dfdef042ad1a2d3ba454b7a254fb868f4ee738"
QUINTIC = Polynomial([0,0,0,10,-15,6])
SEPTIC = Polynomial([0,0,0,0,35,-84,70,-20])


def metrics(profile, lift, duration):
    def peak(order):
        derivative = profile.deriv(order)
        roots = derivative.deriv().roots()
        points = [0.,1.]+[x.real for x in roots if abs(x.imag)<1e-9 and 0<x.real<1]
        return float(max(abs(derivative(np.array(points))))*lift/duration**order)
    jerk = profile.deriv(3)
    scale = lift/duration**3
    return dict(velocity_mm_s=peak(1),acceleration_mm_s2=peak(2),jerk_mm_s3=peak(3),
                join_jerk_mm_s3=float(max(abs(jerk(0)),abs(jerk(1)))*scale),
                rms_jerk_mm_s3=float(np.sqrt((jerk*jerk).integ()(1))*scale))


def study(export):
    prior = ramps.archive("workcell-web-400-probe-ramps.json",PARENT)
    if ramps.study(export)!=prior:
        raise ValueError("Changed geometric enclosure")
    # The derivative is 140 t^3 (1-t)^3, so each ramp stays in the same box.
    t = Polynomial([0,1])
    if SEPTIC.deriv()!=140*t**3*(1-t)**3 or SEPTIC(0)!=0 or SEPTIC(1)!=1:
        raise ValueError("Unverified profile")
    cases = []
    for row in prior["cases"]:
        for ref in row["peaks"]:
            q,s = [metrics(p,prior["lift_mm"],ref["ramp_s"]) for p in (QUINTIC,SEPTIC)]
            if any(not np.isclose(q[k],ref[k],atol=1e-10,rtol=1e-12)
                   for k in ("velocity_mm_s","acceleration_mm_s2","jerk_mm_s3")):
                raise ValueError("Quintic reference mismatch")
            cases.append(dict(ramp_mm=row["ramp_mm"],axial_mm_s=ref["axial_mm_s"],
                              quintic=q,septic=s,lower_mm={k:min(v) for k,v in row["lower_mm"].items()}))
    return dict(schema="daedalus.probe_septic.v1",parent_sha256=PARENT,cases=cases,
                scope="Prescribed Y kinematics on one ramp. Same monotone lift enclosure "
                "for both profiles. RMS excludes the plateau. No actuator or tracking model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
