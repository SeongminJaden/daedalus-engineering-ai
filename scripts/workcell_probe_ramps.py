"""Compare quintic lane 2 ramps at fixed plateau height and axial speed."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from scripts.workcell_probe_correction import ROOT, archive, inputs, lower_gap, scene

PARENT = "f07f27df5cea2d8ae5a7fadaf6ee0576327de3d5ea8513b6f6eec5e9a80ac561"


def peaks(length, speed, lift):
    if min(length,speed,lift)<=0:
        raise ValueError("Expected positive length, speed and lift")
    t = length/speed
    return dict(axial_mm_s=speed,ramp_s=t,velocity_mm_s=15*lift/(8*t),
                acceleration_mm_s2=10*lift/(math.sqrt(3)*t*t),jerk_mm_s3=60*lift/t**3)


def study(export, *, extra_lengths=()):
    control = archive("workcell-web-400-probe-correction.json",PARENT)
    sweep,error = inputs()
    start,_,a,b,_,end = control["breakpoints_mm"]
    lift = control["lift_mm"]
    heights = [0,0,lift,lift,0,0]
    cases = []
    for length in (30,60,120,240,*extra_lengths):
        breaks = [start,a-length,a,b,b+length,end]
        if not all(x<y for x,y in zip(breaks,breaks[1:])):
            raise ValueError("Invalid ramp placement")
        cases.append(dict(ramp_mm=length,breakpoints_mm=breaks,
                          lift_integral_mm2=lift*(b-a+length),
                          peaks=[peaks(length,s,lift) for s in (125,250,500)],
                          lower_mm={}))
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scene(path,sweep["sha256"][key])*1000
        for row in cases:
            breaks = row["breakpoints_mm"]
            bounds = []
            for i,(x0,x1) in enumerate(zip(breaks,breaks[1:])):
                y0,y1 = sorted(heights[i:i+2])
                bounds.append(lower_gap(tri,np.array([x0,783.6+y0,85])-error,
                                        np.array([x1,783.6+y1,85])+error))
            row["lower_mm"][key] = bounds
        if cases[0]["lower_mm"][key]!=control["cases"][key]["piece_lower_mm"]:
            raise ValueError("Changed baseline")
    return dict(schema="daedalus.probe_ramps.v1",parent_sha256=PARENT,xyz_error_mm=error.tolist(),
                lift_mm=lift,cases=cases,scope="Absolute Y peaks at constant X speed. One-sided "
                "jerk at quintic joins. Continuous ball clearance enclosures with registered error. "
                "No tracking, actuator or inspection response model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
