"""Compare named workcell node bounds in the static world frame."""
import argparse
import io
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_web_occlusion_workcell import digest, prepare


def bounds(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local bounds size budget")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    result = {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        vertices = trimesh.transform_points(scene.geometry[geom].vertices, transform)
        if not len(vertices) or not np.isfinite(vertices).all():
            raise ValueError("Empty or nonfinite node geometry")
        result[name] = np.array([vertices.min(axis=0), vertices.max(axis=0)])
    if not result:
        raise ValueError("No geometry nodes")
    return result


def compare(blob, tolerance_mm=.1):
    if not math.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative millimetre tolerance")
    source, _ = prepare()
    a, b = bounds(source), bounds(blob)
    rows = {}
    for name in sorted(a.keys() & b.keys()):
        delta = (b[name]-a[name])*1000
        error = float(np.max(np.abs(delta)))
        rows[name] = dict(source_bounds_m=a[name].tolist(), supplied_bounds_m=b[name].tolist(),
                          signed_bound_delta_mm=delta.tolist(), max_axis_error_mm=error,
                          exceeds_screen=error > tolerance_mm)
    return dict(schema="daedalus.web_scene_bounds.v1",source_sha256=digest(source),
                supplied_sha256=digest(blob),status="measured",tolerance_mm=tolerance_mm,
                missing_nodes=sorted(a.keys()-b.keys()),added_nodes=sorted(b.keys()-a.keys()),
                changed_nodes={name:r for name,r in rows.items() if r["exceeds_screen"]},
                shared_nodes=len(rows),max_axis_error_mm=max((r["max_axis_error_mm"] for r in rows.values()),default=None),
                scope="Static world AABBs from mesh vertices at the stored node transforms. "
                      "Animation, shape changes with matching bounds and renamed nodes require separate review.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--tolerance-mm", type=float, default=.1)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes() if args.candidate else prepare()[0],
                             args.tolerance_mm), indent=2, allow_nan=False))
