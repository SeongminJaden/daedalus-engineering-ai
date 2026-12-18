"""Recover upright dowel axes from the two end rings of the archived GLBs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.paired_dowel_plate import PIN_RADIUS

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/dowel-pair.zip"


def fit_axis(vertices):
    """Accept only the fixture's vertical 10 mm diameter, two-ring pin geometry."""
    rings = []
    levels = np.unique(vertices[:, 2])
    if len(levels) != 2 or not levels[0] < 0 < levels[1]:
        raise ValueError("Expected two end planes spanning the gauge plane")
    for z in levels:
        xy = np.unique(vertices[vertices[:, 2] == z, :2], axis=0)
        origin = xy.mean(axis=0)
        local = xy-origin
        design = np.column_stack((2*local, np.ones(len(local))))
        coeff, _, rank, _ = np.linalg.lstsq(design, (local**2).sum(axis=1), rcond=None)
        center = origin+coeff[:2]
        radial = xy-center
        angles = np.sort(np.arctan2(radial[:, 1], radial[:, 0]))
        gaps = np.diff(np.r_[angles, angles[0]+2*np.pi])
        if (rank != 3 or gaps.max() >= np.pi/2 or
                np.max(abs(np.linalg.norm(radial, axis=1)-PIN_RADIUS)) > 1e-5):
            raise ValueError("Incomplete or distorted reference pin")
        rings.append(center)
    if np.linalg.norm(rings[1]-rings[0]) > 1e-5:
        raise ValueError("Nonparallel pin")
    return np.r_[np.mean(rings, axis=0), 0.]


def measure(blob):
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)

    def part(node):
        pose, key = scene.graph[node]
        return scene.geometry[key].copy().apply_transform(pose).apply_scale(1000)

    plate = part("dowel-plate")
    pins = [part(f"dowel-{i}") for i in range(2)]
    axes = np.array([fit_axis(pin.vertices) for pin in pins])
    bounds = np.array([pin.bounds.mean(axis=0) for pin in pins])

    def clearance(points):
        _, distances, _ = trimesh.proximity.closest_point_naive(plate, points)
        return ((distances-PIN_RADIUS)*1000).round(5).tolist()

    return dict(glb_sha256=sha256(blob).hexdigest(), axes_mm=axes.round(8).tolist(),
                pitch_mm=round(float(np.linalg.norm(axes[1]-axes[0])), 8),
                box_bias_um=((bounds-axes)*1000).round(5).tolist(),
                fitted_margin_um=clearance(axes), box_margin_um=clearance(bounds))


def study():
    with ZipFile(ARCHIVE) as archive:
        trials = {}
        for ref in json.loads(archive.read("measurements.json"))["trials"]:
            name = ref["name"]
            result = measure(archive.read(f"dowel-{name}.glb"))
            if result["glb_sha256"] != ref["glb_sha256"]:
                raise ValueError("Control digest mismatch")
            trials[name] = result
    return dict(schema="daedalus.dowel_registration.v1", trials=trials)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
