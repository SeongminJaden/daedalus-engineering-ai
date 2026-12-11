"""Measure projected surface intervals and gaps in a rectangular glTF section."""

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def _spans(segments, window):
    """Clip each (projected, transverse) segment before taking its projection."""
    left, right, bottom, top = window
    for (x0, y0), (x1, y1) in segments:
        if y0 > y1:
            x0, x1, y0, y1 = x1, x0, y1, y0
        if y1 < bottom or y0 > top:
            continue
        if y0 < bottom or y1 > top:
            slope = (x1 - x0) / (y1 - y0)
            x0 += slope * max(0., bottom - y0)
            x1 -= slope * max(0., y1 - top)
        lo, hi = max(left, min(x0, x1)), min(right, max(x0, x1))
        if lo <= hi:
            yield float(lo), float(hi)


def measure(scene: trimesh.Scene, *, plane: str, at: float, project: str,
            window, tolerance: float = 1e-8) -> dict:
    """Slice in world metres. Window bounds follow the projection then remaining axis.

    A gap is an interior separation between projected surface intervals. Choose a
    window containing the complete profiles whose widths are being measured.
    """
    axes = ("x", "y", "z")
    if plane not in axes or project not in axes or plane == project:
        raise ValueError("Choose distinct plane and projection axes from x, y, z")
    bounds = np.asarray(window, dtype=float)
    if (bounds.shape != (4,) or not np.isfinite(bounds).all()
            or bounds[0] >= bounds[1] or bounds[2] >= bounds[3]):
        raise ValueError("Window requires two finite, increasing pairs of bounds")
    if not np.isfinite(at) or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Expected a finite station and finite nonnegative tolerance")

    transverse = next(axis for axis in axes if axis not in (plane, project))
    normal = np.eye(3)[axes.index(plane)]
    mesh = scene.to_mesh()
    if mesh.is_empty or not np.isfinite(mesh.vertices).all():
        raise ValueError("Expected a nonempty scene with finite mesh vertices")
    segments = trimesh.intersections.mesh_plane(mesh, normal, at * normal)
    projected = segments[:, :, [axes.index(project), axes.index(transverse)]]
    intervals = []
    for lo, hi in sorted(_spans(projected, bounds)):
        if intervals and lo <= intervals[-1][1] + tolerance:
            intervals[-1][1] = max(intervals[-1][1], hi)
        else:
            intervals.append([lo, hi])
    gaps = [b[0] - a[1] for a, b in zip(intervals, intervals[1:])]
    return dict(plane=plane, at_m=at, project=project, transverse=transverse,
                window_m=bounds.tolist(), tolerance_m=tolerance, interval_count=len(intervals),
                projected_intervals_m=intervals, widths_m=[hi - lo for lo, hi in intervals],
                gaps_m=gaps, minimum_gap_m=min(gaps, default=None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Binary glTF scene in metres")
    parser.add_argument("--plane", required=True, choices="xyz", help="Plane normal axis")
    parser.add_argument("--at", required=True, type=float, help="Plane coordinate in metres")
    parser.add_argument("--project", required=True, choices="xyz")
    parser.add_argument("--window", required=True, nargs=4, type=float,
                        metavar=("LOW", "HIGH", "TRANSVERSE_LOW", "TRANSVERSE_HIGH"))
    parser.add_argument("--tolerance", type=float, default=1e-8, help="Interval merge tolerance in metres")
    args = parser.parse_args()
    try:
        blob = args.input.read_bytes()
        scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        result = measure(scene, plane=args.plane, at=args.at, project=args.project,
                         window=args.window, tolerance=args.tolerance)
        result["sha256"] = hashlib.sha256(blob).hexdigest()
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
