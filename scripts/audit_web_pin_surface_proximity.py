"""Screen sampled workcell pin vertices against fixed triangle surfaces."""
import json

import numpy as np
import trimesh

from scripts.audit_web_single_pin_channel import drop_channel
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.prepare_complex_workcell_motion import SOURCE, TRACKS, build
from scripts.prepare_web_occlusion_workcell import digest


def nearest(points, triangles):
    """Exact point-to-triangle distance for the supplied points."""
    if not len(triangles) or not np.isfinite(triangles).all() or not np.isfinite(points).all():
        raise ValueError("Finite nonempty triangles and points required")
    lower, upper = triangles.min(axis=1), triangles.max(axis=1)
    centers = triangles.mean(axis=1)
    from scipy.spatial import cKDTree
    _, seed = cKDTree(centers).query(points)
    distances, indices = [], []
    for point, first in zip(points, seed, strict=True):
        closest = trimesh.triangles.closest_point(triangles[first:first+1], point[None, :])[0]
        upper_bound = np.linalg.norm(closest-point)
        delta = np.maximum(np.maximum(lower-point, point-upper), 0)
        possible = np.flatnonzero(np.linalg.norm(delta, axis=1) <= upper_bound + 1e-12)
        projected = trimesh.triangles.closest_point(triangles[possible], np.repeat(point[None, :], len(possible), axis=0))
        values = np.linalg.norm(projected-point, axis=1)
        index = int(np.argmin(values))
        distances.append(float(values[index]))
        indices.append(int(possible[index]))
    return np.array(distances), np.array(indices)


def fixed_surfaces():
    scene = trimesh.load_scene(SOURCE, process=False)
    fixed, owners = [], []
    for name in sorted(scene.graph.nodes_geometry):
        if name in TRACKS:
            continue
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        fixed.append(mesh.triangles)
        owners.extend([name]*len(mesh.faces))
    return np.concatenate(fixed), np.asarray(owners)


def audit():
    source, _ = build()
    triangles, owners = fixed_surfaces()
    baseline = at_time(geometry(source), .5)
    rows = {}
    for name in TRACKS:
        candidate = drop_channel(source, name)
        altered = at_time(geometry(candidate), .5)
        pair = {}
        for label, state in (("source", baseline), ("channel_dropped", altered)):
            distances, indices = nearest(state[1][name][0], triangles)
            worst = int(np.argmin(distances))
            pair[label] = dict(vertices=len(distances), min_mm=float(distances[worst]*1000),
                               median_mm=float(np.median(distances)*1000),
                               nearest_node=str(owners[indices[worst]]),
                               vertices_within_0_1mm=int(np.sum(distances <= .0001)))
        rows[name] = dict(candidate_sha256=digest(candidate), **pair)
    return dict(schema="daedalus.web_pin_surface_proximity.v1", source_sha256=digest(source),
                time_s=.5, pins=rows,
                scope="Unsigned nearest fixed-triangle distances at pin vertices only. "
                      "Other moving pins are excluded. No triangle-interior collision, "
                      "solid containment or continuous clearance certification.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
