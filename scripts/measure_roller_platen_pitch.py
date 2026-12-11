"""Equilibrium of a zero-thickness pitch-only platen carrying a central vertical load."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
import trimesh

from scripts.measure_bin_rim_sweep import clip

MAX_PITCH_DEG = 2.
HALF_LENGTH = .075


def lane_points(triangles, x):
    planes = [(0, x-.025, 1), (0, x+.025, -1), (2, -.35, 1), (2, -.05, -1)]
    keep = np.ones(len(triangles), dtype=bool)
    for axis, bound, sign in planes:
        keep &= (sign * (triangles[:, :, axis] - bound)).max(axis=1) >= 0
    polygons = []
    for tri in triangles[keep]:
        polygon = tri
        for axis, bound, sign in planes:
            polygon = clip(polygon, axis, bound, sign)
            if not len(polygon):
                break
        if len(polygon):
            polygons.append(polygon)
    if not polygons:
        raise ValueError("Empty roller lane")
    return np.unique(np.concatenate(polygons), axis=0)


def equilibrium(lanes, center_x):
    """Minimize centre height under unilateral contact for slopes within ±2°."""
    xyz = np.concatenate(lanes)
    x = (xyz[:, 0] - center_x) * 1000
    top = xyz[:, 1].max()
    y = (xyz[:, 1] - top) * 1000
    limit = np.tan(np.radians(MAX_PITCH_DEG))
    # Any point inside this inner strip remains inside the physical 150 mm
    # face throughout the stated pitch range. It supplies a necessary constraint.
    inner = abs(x) <= HALF_LENGTH * 1000 * np.cos(np.radians(MAX_PITCH_DEG))
    if not inner.any():
        raise ValueError("No potential support in the common footprint")
    fit = linprog([1., 0.], A_ub=np.c_[-np.ones(inner.sum()), -x[inner]],
                  b_ub=-y[inner], bounds=[(None,None), (-limit, limit)], method="highs",
                  options={"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10})
    if not fit.success:
        raise ValueError(fit.message)
    h, slope = fit.x
    # Check every vertex in the larger, level footprint. The extrema of a
    # linear plane gap on each clipped triangle occur at these vertices.
    required = np.max(y - slope*x)
    if required - h > 1e-7:
        raise ValueError("Outer footprint does not certify the inner-strip optimum")
    if abs(required) <= 1e-10:
        slope, required = 0., 0.  # level is an optimal member if tied
    # Multiple equilibria are possible with a single support on the load line.
    # Use the whole outer footprint for an interval of certified optimal slopes.
    nonzero = abs(x) > 1e-12
    ratios = np.divide(y-required, x, out=np.zeros_like(x), where=nonzero)
    lo = max(-limit, np.max(ratios[x > 1e-12], initial=-np.inf))
    hi = min(limit, np.min(ratios[x < -1e-12], initial=np.inf))
    if lo <= hi:
        slope = float(np.clip(0., lo, hi))
    elif lo - hi <= 1e-10:
        lo = hi = float(slope)
    else:
        raise ValueError("Certified optimum slope interval is empty")
    gaps = []
    for lane in lanes:
        gap = required + slope * ((lane[:, 0]-center_x)*1000) - (lane[:, 1]-top)*1000
        under_face = abs(lane[:, 0] - center_x) <= HALF_LENGTH / np.sqrt(1 + slope**2)
        if not under_face.any() or gap[under_face].min() - gap.min() > 1e-7:
            raise ValueError("Lane minimum lies beyond the tilted footprint")
        gaps.append(float(gap.min()))
    active = (abs(required + slope*x - y) <= 1e-7) & inner
    if not active.any():
        raise ValueError("No supporting contacts in guaranteed footprint")
    support = xyz[active]
    span = support[:, 0].min(), support[:, 0].max()
    if span[0] > center_x + 1e-10 or span[1] < center_x - 1e-10:
        raise ValueError("Pitch stop or applied moment needed for this solution")
    return dict(pitch_deg=float(np.degrees(np.arctan(slope))), center_y_m=float(top + required/1000),
                lowering_from_level_mm=float(-required), gaps_mm=gaps,
                support_x_span_m=list(map(float, span)),
                certified_optimal_pitch_interval_deg=np.degrees(np.arctan([lo,hi])).tolist())


def inspect(path):
    triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
    lanes = [lane_points(triangles, i*.05) for i in range(24)]
    rows = [equilibrium(lanes[i:i+3], (i+1)*.05) for i in range(22)]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), placements_by_first_roller=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(dict(job=400, pitch_range_deg=[-MAX_PITCH_DEG,MAX_PITCH_DEG],
                          assumptions=["Rigid, zero-thickness rectangular face at fixed XZ centre",
                                       "Vertical load at the face centre, with moment-free horizontal guidance",
                                       "Translation in Y and rotation about Z only; quasi-static potential minimum",
                                       "Unilateral nonpenetration, with no deformation, impact or rolling model"],
                          contact_tolerance_mm=1e-7,
                          platen_dimensions_mm=[150,300], source=inspect(args.source),
                          export=inspect(args.export)), indent=2, allow_nan=False))
