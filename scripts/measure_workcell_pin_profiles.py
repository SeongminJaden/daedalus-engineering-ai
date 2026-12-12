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


def translated_axis_check(loops, axis, low, high):
    """Test one shared lateral offset and a translation-independent diameter bound."""
    from scipy.spatial import ConvexHull
    from scipy.spatial.distance import pdist

    points = np.vstack(loops)
    hull = points[ConvexHull(points).vertices]
    pair_distance = -1.
    for i, point in enumerate(hull[:-1]):
        distances = np.linalg.norm(hull[i+1:] - point, axis=1)
        j = int(distances.argmax())
        if distances[j] > pair_distance:
            pair_distance = float(distances[j])
            ends = [i, i + 1 + j]
    diameter = pair_distance * 1000
    # Use the enclosing-circle centre as a candidate; direct checks certify
    # a feasible annulus without relying on optimality of this candidate.
    center, _ = trimesh.nsphere.minimum_nsphere(hull)
    # Every enclosing disk must contain the three selected vertices. For an
    # acute triangle the least enclosing radius is its circumradius.
    far = hull[np.argsort(np.linalg.norm(hull - center, axis=1))[-3:]]
    sides = np.sort(pdist(far) * 1000)
    u, v = (far[1:] - far[0]) * 1000
    double_area = abs(u[0] * v[1] - u[1] * v[0])
    required_radius = diameter / 2
    if double_area and sides[2]**2 < sides[0]**2 + sides[1]**2:
        required_radius = max(required_radius, float(np.prod(sides) / (2 * double_area)))
    # If the candidate fits the outer circle, try small offsets to satisfy
    # the inner bound too. Only an explicit passing witness certifies a fit.
    if required_radius <= high and np.max(np.linalg.norm(points - center, axis=1)) * 1000 <= high:
        grid = [(x, y) for x in range(-6, 7) for y in range(-6, 7)]
        for x, y in sorted(grid, key=lambda xy: xy[0]**2 + xy[1]**2):
            candidate = center + np.array([x, y]) * .00001
            if np.max(np.linalg.norm(points - candidate, axis=1)) * 1000 > high:
                continue
            if all((r := enclosed_radius_mm(loop, candidate)) is not None and r >= low for loop in loops):
                center = candidate
                break
    extents = [radial_bounds_mm(loop, center) for loop in loops]
    inside = all(b is not None for b in extents)
    minimum = min(b[0] for b in extents) if inside else None
    maximum = float(np.max(np.linalg.norm(points - center, axis=1)) * 1000)
    if diameter > 2 * high:
        status = "impossible_by_diameter"
    elif required_radius > high:
        status = "impossible_by_three_points"
    elif inside and minimum >= low and maximum <= high:
        status = "feasible_at_witness"
    else:
        status = "unresolved"
    return dict(status=status, translation_xy_mm=((center - axis) * 1000).tolist(),
                inner_mm=minimum, outer_mm=maximum, diameter_lower_bound_mm=diameter,
                required_outer_radius_lower_bound_mm=required_radius,
                diameter_witness_xy_m=hull[ends].tolist(), triangle_witness_xy_m=far.tolist())


def measure(path, radial_band=None, check_translation=False, roller_index=None):
    if roller_index is not None and (type(roller_index) is not int or not 0 <= roller_index < 24):
        raise ValueError("Expected a roller index from 0 through 23")
    if check_translation and radial_band is None:
        raise ValueError("Translation check requires a radial band")
    if radial_band is not None:
        low, high = radial_band
        if not (np.isfinite(radial_band).all() and 0 < low <= high):
            raise ValueError("Expected positive finite radial limits in ascending order")
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    indices = range(24) if roller_index is None else [roller_index]
    axes = {i: np.array([i * .05, .78]) for i in indices}
    rows = []
    bank_passes = {"+Z": set(indices), "-Z": set(indices)}
    site_loops = {}
    for z in STATIONS_Z_M:
        cut = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        loops = [cut.vertices[entity.points, :2] for entity in cut.entities] if cut is not None else []
        matches = []
        for i, axis in axes.items():
            contours = [(loop, b) for loop in loops if (b := radial_bounds_mm(loop, axis)) is not None]
            bounds = [b for _, b in contours]
            if check_translation and len(contours) == 1:
                site_loops.setdefault((i, z < 0), []).append(contours[0][0])
            radii = [b[0] for b in bounds]
            if radii:
                matches.append(dict(roller=i, count=len(radii), boundary_radii_mm=sorted(radii)))
                if radial_band is not None:
                    matches[-1]["radial_extents_mm"] = sorted(bounds)
            if radial_band is not None and not (len(bounds) == 1 and low <= bounds[0][0] and bounds[0][1] <= high):
                bank_passes["+Z" if z > 0 else "-Z"].discard(i)
        rows.append(dict(z_m=z, enclosing_profiles=matches))
    result = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), stations=rows)
    if roller_index is not None:
        result["roller_index"] = roller_index
    if radial_band is not None:
        result.update(radial_band_mm=radial_band, passing_all_stations={k: sorted(v) for k, v in bank_passes.items()})
    if check_translation:
        result["translation_checks"] = {
            f"pin-{i:02}-{int(negative)}": translated_axis_check(contours, axes[i], low, high)
            for (i, negative), contours in sorted(site_loops.items()) if len(contours) == 3
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("--radial-band-mm", nargs=2, type=float, metavar=("INNER", "OUTER"),
                        help="Require one enclosing profile entirely within this annulus at each station")
    parser.add_argument("--check-translation", action="store_true", help="Test a common translated axis across three observed sections")
    parser.add_argument("--roller-index", type=int, choices=range(24), help="Inspect only this source roller axis")
    args = parser.parse_args()
    print(json.dumps(measure(args.mesh, args.radial_band_mm, args.check_translation, args.roller_index), indent=2, allow_nan=False))
