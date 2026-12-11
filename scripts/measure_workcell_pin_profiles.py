"""Measure closed axle-pin contours enclosing each nominal axis in the job 400 workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.isolate_workcell_roller import STATIONS_Z_M


def enclosed_radius_mm(loop, axis):
    """Return distance to a closed contour with a nonzero winding about the axis."""
    if len(loop) < 4 or not np.array_equal(loop[0], loop[-1]):
        return None
    a, b = loop[:-1] - axis, loop[1:] - axis
    edges = b - a
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    up = (a[:, 1] <= 0) & (b[:, 1] > 0) & (cross > 0)
    down = (a[:, 1] > 0) & (b[:, 1] <= 0) & (cross < 0)
    if up.sum() == down.sum():
        return None
    norm2 = np.sum(edges * edges, axis=1)
    t = np.divide(-np.sum(a * edges, axis=1), norm2, out=np.zeros_like(norm2), where=norm2 > 0)
    radius = np.linalg.norm(a + edges * t.clip(0, 1)[:, None], axis=1).min()
    return float(radius * 1000) if radius > 1e-12 else None


def radial_bounds_mm(loop, axis):
    inner = enclosed_radius_mm(loop, axis)
    if inner is None:
        return None
    # On a straight edge the distance to the axis is greatest at an endpoint.
    outer = float(np.max(np.linalg.norm(loop - axis, axis=1)) * 1000)
    return inner, outer


def measure(path, radial_band=None):
    if radial_band is not None:
        low, high = radial_band
        if not (np.isfinite(radial_band).all() and 0 < low <= high):
            raise ValueError("Expected positive finite radial limits in ascending order")
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    axes = [np.array([i * .05, .78]) for i in range(24)]
    rows = []
    bank_passes = {"+Z": set(range(24)), "-Z": set(range(24))}
    for z in STATIONS_Z_M:
        cut = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        loops = [cut.vertices[entity.points, :2] for entity in cut.entities] if cut is not None else []
        matches = []
        for i, axis in enumerate(axes):
            bounds = [b for loop in loops if (b := radial_bounds_mm(loop, axis)) is not None]
            radii = [b[0] for b in bounds]
            if radii:
                matches.append(dict(roller=i, count=len(radii), boundary_radii_mm=sorted(radii)))
                if radial_band is not None:
                    matches[-1]["radial_extents_mm"] = sorted(bounds)
            if radial_band is not None and not (len(bounds) == 1 and low <= bounds[0][0] and bounds[0][1] <= high):
                bank_passes["+Z" if z > 0 else "-Z"].discard(i)
        rows.append(dict(z_m=z, enclosing_profiles=matches))
    result = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), stations=rows)
    if radial_band is not None:
        result.update(radial_band_mm=radial_band, passing_all_stations={k: sorted(v) for k, v in bank_passes.items()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("--radial-band-mm", nargs=2, type=float, metavar=("INNER", "OUTER"),
                        help="Require one enclosing profile entirely within this annulus at each station")
    args = parser.parse_args()
    print(json.dumps(measure(args.mesh, args.radial_band_mm), indent=2, allow_nan=False))
