"""Local surface-clearance bounds for the synthetic process elbow, in mm."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts.web_process_elbow import build

LENGTH = 24 + 75 * np.pi / 2
INTERVALS = 128


def centers():
    # Independent drawing dimensions, with 12 mm tangent runs at both ports.
    s = np.linspace(0, LENGTH, INTERVALS + 1) - 12
    theta = np.clip(s / 75, 0, np.pi / 2)
    x = 75 * np.sin(theta) + np.minimum(s, 0)
    y = 75 * (1 - np.cos(theta)) + np.maximum(s - 75 * np.pi / 2, 0)
    return np.column_stack((x, y, np.zeros_like(x)))


def bounds(triangles):
    if not len(triangles) or not np.isfinite(triangles).all():
        raise ValueError("No usable surface")
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    minimum = np.inf
    for p in centers():
        # A surface within 25 mm must intersect this cube.
        near = triangles[((lo <= p + 25) & (hi >= p - 25)).all(axis=1)]
        if not len(near):
            raise ValueError("Missing wall or incorrect registration")
        points = trimesh.triangles.closest_point(near, np.broadcast_to(p, (len(near), 3)))
        distance = np.linalg.norm(points - p, axis=1).min()
        if not np.isfinite(distance) or distance > 25:
            raise ValueError("Missing wall or incorrect registration")
        minimum = min(minimum, float(distance))
    # Distance to a fixed surface changes by at most the center displacement.
    return max(0, minimum - LENGTH / (2 * INTERVALS)), minimum


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    triangles = scene.to_mesh().triangles * 1000
    low, high = bounds(triangles)
    return dict(case="process-elbow-001", status="local source only",
                sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                triangles=len(triangles), samples=INTERVALS + 1,
                min_distance_mm=[float(low), high],
                radius_19_clear=bool(low > 19), radius_21_intersects=bool(high < 21))


if __name__ == "__main__":
    print(json.dumps(measure(build()), indent=2))
