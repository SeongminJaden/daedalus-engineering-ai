"""Continuous geometric bounds for an eight-lane serpentine inspection route."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_mount import envelope
from scripts.workcell_probe_stem import LENGTH, STEP, ROOT, RADIUS, swept_box
from scripts.workcell_spherical_tip import archive, lower_gap, scene

PARENT = "59cfea133a94e160e6f0f2494ff600d60e41efcf156fb52ab931e45baa2852af"
LIFT = 50.


def route():
    y = 770+.1+RADIUS
    x = 25
    for i in range(8):
        z = 103-9*i
        end = 1150-x
        yield i, "approach", [x,y+LIFT,z], [x,y,z]
        yield i, "scan", [x,y,z], [end,y,z]
        yield i, "retract", [end,y,z], [end,y+LIFT,z]
        if i < 7:
            yield i, "transfer", [end,y+LIFT,z], [end,y+LIFT,z-9]
        x = end


def support_bounds(triangles, error):
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)

    def bound(box):
        # Extend the existing lane 7 box through lane 0 and the full lift.
        a, b = box
        delta = np.maximum(a-hi, lo-(b+[0, LIFT, 63]))
        return float(np.linalg.norm(delta.clip(min=0), axis=1).min())

    return dict(stem_mm=min(bound(swept_box(40,t,t+STEP,2.5,error)) for t in range(0,LENGTH,STEP)),
                flange_mm=bound(envelope(LENGTH,40,error)))


def inputs():
    mount = archive("workcell-web-400-probe-mount.json", PARENT)
    stem = archive("workcell-web-400-probe-stem.json", mount["parent_sha256"])
    ball = archive("workcell-web-400-spherical-tip.json", stem["parent_sha256"])
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    sweep = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    error = np.array(ball["xyz_error_mm"])
    if LENGTH != stem["length_mm"] or RADIUS != ball["radius_mm"]:
        raise ValueError("Changed assembly")
    return sweep, error


def study(export):
    sweep, error = inputs()
    cases = {}
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        tri = scene(path, sweep["sha256"][key])*1000
        legs = []
        for lane, phase, a, b in route():
            if phase == "scan":
                # Reversal preserves the swept volume and the vertex witness.
                result = ball["cases"][key]["100"][lane]
            else:
                gap = lower_gap(tri, np.minimum(a,b)-error, np.maximum(a,b)+error)
                result = dict(status="clear" if gap > 0 else "unresolved", lower_mm=gap)
            legs.append(dict(lane=lane, phase=phase, start_mm=a, end_mm=b, ball=result))
        cases[key] = dict(legs=legs, support_lower=support_bounds(tri,error))
    return dict(schema="daedalus.probe_route.v1", parent_sha256=PARENT, lift_mm=LIFT,
                length_mm=sum(float(np.linalg.norm(np.subtract(a,b))) for _,_,a,b in route()),
                cases=cases, scope="Prescribed rigid path at +100 µm. Reuse archived horizontal "
                "sweeps. Continuous segment bounds include translations and 2.5 degree support tilt. "
                "Motion continues through modeled contact. No robot reach or force model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
