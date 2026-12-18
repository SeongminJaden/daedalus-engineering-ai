"""Compare ideal gauges and jointly clocked polygonal pins on the archived extrusions."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from scripts.dowel_registration import ARCHIVE, PIN_RADIUS, fit_axis


def margins(bore, center, offsets, degrees):
    """Minimum inward edge-normal slack, in micrometers, over all pin vertices."""
    hull = ConvexHull(bore)
    if len(hull.vertices) != len(bore):
        raise ValueError("Expected a strictly convex reference bore")
    normals = hull.equations[:, :2]
    gaps = -hull.equations[:, 2] - normals @ center
    if gaps.min() <= 0:
        raise ValueError("Pin axis outside bore")
    slack = []
    for theta in np.deg2rad(degrees):
        c, s = np.cos(theta), np.sin(theta)
        rotated = offsets @ np.array([[c, s], [-s, c]])
        slack.append((gaps - (normals @ rotated.T).max(axis=1)).min())
    return (gaps.min()-PIN_RADIUS)*1000, np.array(slack)*1000


def sweep(blob):
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)

    def vertices(name):
        pose, key = scene.graph[name]
        return scene.geometry[key].copy().apply_transform(pose).vertices*1000

    plate = vertices("dowel-plate")
    # These two reference GLBs have only corner and bore vertices on each cap.
    xy = np.unique(plate[plate[:, 2] > 0, :2], axis=0)
    angles = np.arange(3600)/10
    gauges, profiles = [], []
    for i in range(2):
        pin = vertices(f"dowel-{i}")
        axis = fit_axis(pin)[:2]
        bore = xy[np.linalg.norm(xy-axis, axis=1) < 6]
        offsets = np.unique(pin[pin[:, 2] > 0, :2], axis=0)-axis
        gauge, profile = margins(bore, axis, offsets, angles)
        gauges.append(gauge)
        profiles.append(profile)
    pair = np.minimum(*profiles)
    return dict(glb_sha256=sha256(blob).hexdigest(), ideal_pair_um=round(float(min(gauges)), 5),
                zero_um=round(float(pair[0]), 5), minimum_um=round(float(pair.min()), 5),
                maximum_um=round(float(pair.max()), 5), positive_samples=int((pair > 0).sum()),
                paired_margin_um=pair.round(5).tolist())


def study():
    with ZipFile(ARCHIVE) as archive:
        trials = {}
        for reference in json.loads(archive.read("measurements.json"))["trials"]:
            name = reference["name"]
            row = sweep(archive.read(f"dowel-{name}.glb"))
            if row["glb_sha256"] != reference["glb_sha256"]:
                raise ValueError("GLB digest mismatch")
            trials[name] = row
    return dict(schema="daedalus.dowel_rotation.v1", start_deg=0, step_deg=.1, samples=3600, trials=trials)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, allow_nan=False))
