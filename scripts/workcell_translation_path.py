"""Resolve all clearance transitions along the continuous reference chord translation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_frame_yaw import ORIGIN, ROOT, registration


def intervals(slack, normals, radial, sign, limit=20.):
    """Intersect strict facet inequalities in t = tan(abs(angle)/2), in micrometers."""
    radius = np.linalg.norm(radial)
    if sign not in (-1, 1) or not 0 < limit < 2*radius:
        raise ValueError("Invalid orientation or chord length")
    end = limit/np.sqrt(4*radius**2-limit**2)
    a = slack + 2*(normals @ radial)
    b = -2*sign*(normals @ np.array([-radial[1], radial[0]]))
    disc = b*b - 4*a*slack
    q = -.5*(b+np.copysign(np.sqrt(np.maximum(disc, 0)), b))
    with np.errstate(divide="ignore", invalid="ignore"):
        roots = np.stack((q/a, slack/q))
    roots[:,disc<0] = np.nan
    roots[:, (a==0) & (b==0)] = np.nan
    cuts = np.unique(np.r_[0., roots[(roots>0)&(roots<end)], end])
    mid = (cuts[1:]+cuts[:-1])/2
    clear = np.all((a*mid[:,None]+b)*mid[:,None]+slack>0, axis=1)
    distances = 2*radius*cuts/np.hypot(1.,cuts)
    distances[-1] = limit
    return dict(start_clear=bool(np.all(slack>0)), end_clear=bool(np.all((a*end+b)*end+slack>0)),
                open_intervals_um=[[float(distances[i]),float(distances[i+1])] for i in np.flatnonzero(clear)])


def study(visual, *, candidate=False):
    frame = registration(visual, candidate)
    source = registration((ROOT/"complex-workcell-001.glb").read_bytes(), True)
    if source.digest != frame.ref["source_sha256"] or not np.array_equal(frame.axes, source.axes):
        raise ValueError("Unmatched registration")
    index = int(np.linalg.norm(frame.axes-ORIGIN, axis=1).argmax())
    radial = (frame.axes[index]-ORIGIN)*1e6
    cases = []
    for sign in (-1,1):
        def paths(scene):
            return [intervals(s, scene.normals, radial, sign) for s in scene.slack]
        cases.append(dict(sign=sign, source=paths(source), visual=paths(frame)))
    return dict(schema="daedalus.workcell_translation_path.v1", source_sha256=source.digest,
                visual_sha256=frame.digest, collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"], reference_index=index,
                diameter_mm=19.96, cases=cases, scope="Common translation equal to the reference bore's "
                "yaw chord. Open intervals exclude contact. Endpoint flags describe zero and 20 micrometers.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
