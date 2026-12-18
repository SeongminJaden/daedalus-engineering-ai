"""Can one planar registration explain the four directional support midpoints?"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from scripts.workcell_jaw_closure import CENTRES_M, ROOT, closure, scene

PRIOR = "f42e6802c57bc17d14c0bef81b06dcb3d10afbdf15abde6fd287af4e1896f8ea"
ANGLES = (0, 45, 90, 135)
RAD = np.deg2rad(ANGLES)
AXES = np.column_stack([np.cos(RAD), np.sin(RAD)])


def fit(midpoints):
    """Chebyshev fit. Keep the optimum inside a 0.5 mm registration disk."""
    b = np.asarray(midpoints)
    if b.shape != (4,) or not np.isfinite(b).all():
        raise ValueError("Expected four finite midpoints")
    constraints = np.column_stack([np.vstack([AXES, -AXES]), -np.ones(8)])
    solution = linprog([0, 0, 1], A_ub=constraints, b_ub=np.r_[b, -b],
                       bounds=(None, None), options={"primal_feasibility_tolerance": 1e-10})
    if not solution.success or np.linalg.norm(solution.x[:2]) > .5:
        raise ValueError("Unverified registration range")
    shift = solution.x[:2]
    residual = b-AXES@shift
    if abs(np.max(abs(residual))-solution.fun) > 1e-8:
        raise ValueError("Inconsistent residual")
    return dict(shift_xz_mm=shift.round(8).tolist(), residual_mm=residual.round(8).tolist(),
                peak_mm=round(float(solution.fun), 8))


def verify_window(local, expected):
    # A 24 mm strip shifted laterally by <=0.5 mm contains the 23 mm
    # strip and lies inside the 25 mm strip. Compare BOTH support edges.
    narrow, wide = (closure(local, depth=d) for d in (23, 25))
    if (narrow != wide or wide["status"] != "opposed"
            or wide["midpoint_mm"] != expected):
        raise ValueError("Directional supports depend on finger placement")


def check_scene(triangles, contacts):
    t = triangles*1000
    lo, hi = t.min(axis=1), t.max(axis=1)
    for name, sample in contacts.items():
        _, i, j = name.split("-")
        x, z = CENTRES_M[int(i)]
        center = np.array([x*1000+(int(j)%3-1)*70, 0, z*1000-(int(j)//3-1)*70])
        # All translated sweeps lie within hypot(31,12)+0.5 < 34 mm.
        keep = ((hi >= center+[-34, 766, -34]).all(axis=1)
                & (lo[:, 0] <= center[0]+34) & (lo[:, 2] <= center[2]+34))
        local = t[keep]-center
        for angle, (c, s) in zip(ANGLES, AXES):
            rotated = local @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
            strip = rotated[(rotated[:, :, 2].min(1) <= 12.5)
                            & (rotated[:, :, 2].max(1) >= -12.5)]
            if np.any(abs(strip[:, :, 0]) >= 27.5):
                raise ValueError("Cannot certify open finger clearance")
            verify_window(strip, sample[f"{angle}deg_24mm"])


def study(export, isolated):
    raw = (ROOT/"workcell-web-400-jaw-angles.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Unexpected input archive")
    prior = json.loads(raw)
    result = dict(schema="daedalus.jaw_center.v1", prior_sha256=PRIOR, angles_deg=ANGLES,
                  depth_mm=24, certified_radius_mm=.5, allowance_mm=.1)
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export),
                      ("isolated", isolated)):
        rows = prior[key]["contacts"]
        check_scene(scene(path, prior[key]["sha256"]), rows)
        result[key] = {k: fit([v[f"{a}deg_24mm"] for a in ANGLES]) for k, v in rows.items()}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("isolated", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.export, args.isolated), indent=2, sort_keys=True, allow_nan=False))
