"""Locate first contact of a flat-ended upright gauge on the 36 job 400 bore axes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_workcell_depth import face_clearance


def entry_bracket(triangles, axis, radius_mm=9.8, top=.790, bottom=.747, tolerance=.000001):
    """Return a clear and a contacting descent distance (mm), or None for full travel."""
    if not np.isfinite([radius_mm, top, bottom, tolerance]).all() or min(radius_mm, tolerance) <= 0 or top <= bottom:
        raise ValueError("Expected positive radius and tolerance and a start above the stop")
    radius = radius_mm / 1000
    xz = triangles[:, :, [0, 2]]
    local = triangles[((xz.min(axis=1) <= axis + radius) &
                       (xz.max(axis=1) >= axis - radius)).all(axis=1)]

    def contacts(depth):
        hits = local[(local[:, :, 1].max(axis=1) >= top - depth) &
                     (local[:, :, 1].min(axis=1) <= top)]
        if not len(hits):
            return False
        # All candidates overlap the gauge's bounding square. A covering
        # window also admits faces whose exact distance exceeds the radius.
        window = np.abs(hits[:, :, [0, 2]] - axis).max() * 2 + radius
        return face_clearance(hits, axis, top - depth, top, window=window)["radius_mm"] <= radius_mm

    lo, hi = 0., top - bottom
    if np.any(local[:, :, 1] >= top):
        raise ValueError("Start above the local geometry")
    if not contacts(hi):
        return None
    while hi - lo > tolerance:
        mid = (lo + hi) / 2
        if contacts(mid):
            hi = mid
        else:
            lo = mid
    return [1000 * lo, 1000 * hi]


def axis_margin(triangles, axis, index):
    nearest = face_clearance(triangles, axis, .747, .790)
    radius = nearest["radius_mm"]
    inner = face_clearance(triangles, axis, .749, .784)
    return dict(index=index, axis_xz_m=axis.tolist(), limiting_point_m=nearest["witness_xyz_m"],
                inner_span_contact_radius_mm=inner["radius_mm"], nominal_contact_diameter_mm=2 * radius, clearance_at_error_limit_mm=radius - 9.6 - .1)


def compare(directory, axis_error=False):
    manifest = json.loads((directory / "manifest.json").read_text())
    axes = np.array(manifest["anchors"]["bushing"]["bounds_centers_m"])[:, [0, 2]]
    result = dict(job=400, gauge_diameter_mm=19.6, start_y_m=.790, stop_y_m=.747,
                  axes_xz_m=axes.tolist())
    if axis_error:
        result = dict(job=400, slab_y_m=[.747, .790], inner_span_y_m=[.749, .784], gauge_diameter_mm=19.2, axis_error_disk_radius_mm=.1)
    for key, file in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / file
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if key == "source" and digest != manifest["sha256"]:
            raise ValueError("Source differs from workcell manifest")
        mesh = trimesh.load_scene(path, process=False).to_mesh()
        triangles = mesh.triangles
        if axis_error:
            result[key] = dict(sha256=digest, sites=[axis_margin(triangles, a, i) for i, a in enumerate(axes)])
        else:
            result[key] = dict(sha256=digest, contact_travel_brackets_mm=[
                entry_bracket(triangles, axis) for axis in axes])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--axis-error", action="store_true", help="Screen a 19.2 mm gauge with 0.1 mm radial axis error")
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, args.axis_error), indent=2, allow_nan=False))
