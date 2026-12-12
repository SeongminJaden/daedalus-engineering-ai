"""Bound registration error for the surviving negative-Z axle of roller 23."""
import argparse
import hashlib
import heapq
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
import trimesh

from scripts.measure_workcell_pin_profiles import STATIONS_Z_M, radial_bounds_mm


def measure(path):
    record = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-pin-axis-translation.json"
    archived = json.loads(record.read_text())["export"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != archived["sha256"]:
        raise ValueError("Expected the archived job 400 WEB export")
    original = archived["witnesses"]["pin-23-1"]
    seed = np.array(original["translation_xy_mm"])
    axis = np.array([23 * .05, .78])
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    loops = []
    for z in STATIONS_Z_M[3:]:
        cut = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        candidates = [cut.vertices[e.points, :2] for e in cut.entities]
        loop, = [p for p in candidates if radial_bounds_mm(p, axis) is not None]
        loops.append(loop)

    def bounds(offset):
        samples = [radial_bounds_mm(loop, axis + offset / 1000) for loop in loops]
        return min(r[0] for r in samples), max(r[1] for r in samples)

    def reserve(offset):
        inner, outer = bounds(offset)
        return min(inner - 5.75, 6.25 - outer)

    trial = minimize(lambda xy: -reserve(xy), seed, method="Nelder-Mead",
                     bounds=[(-.5, .5), (-.5, .5)], options={"xatol": 1e-10, "fatol": 1e-10})
    offset = max((seed, trial.x), key=reserve)
    # Any feasible axis is within 6.25 mm of every contour vertex.
    vertices = (np.vstack(loops) - axis) * 1000
    lower = vertices.max(axis=0) - 6.25
    upper = vertices.min(axis=0) + 6.25
    best = reserve(offset)
    queue = []
    def enqueue(lo, hi):
        mid = (lo + hi) / 2
        value = reserve(mid)
        nonlocal best, offset
        if value > best:
            best, offset = value, mid
        bound = value + np.linalg.norm((hi - lo) / 2) + 1e-10
        heapq.heappush(queue, (-bound, tuple(lo), tuple(hi)))

    enqueue(lower, upper)
    splits = 0
    while -queue[0][0] > best + .00010 and splits < 5000:
        _, lo, hi = heapq.heappop(queue)
        lo, hi = np.array(lo), np.array(hi)
        dim = np.argmax(hi - lo)
        a, b = hi.copy(), lo.copy()
        a[dim] = b[dim] = (lo[dim] + hi[dim]) / 2
        enqueue(lo, a)
        enqueue(b, hi)
        splits += 1
    inner, outer = bounds(offset)
    return dict(job=400, site="pin-23-1", export_sha256=digest, radial_band_mm=[5.75, 6.25],
                nominal_axis_xy_m=axis.tolist(), translation_xy_mm=offset.tolist(),
                measured_inner_mm=inner, measured_outer_mm=outer,
                guaranteed_error_radius_mm=reserve(offset),
                error_radius_upper_bound_mm=min(-queue[0][0],6.25-original["required_outer_radius_lower_bound_mm"]),
                bounding_box_splits=splits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(measure(parser.parse_args().export), indent=2, allow_nan=False))
