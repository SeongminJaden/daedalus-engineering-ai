"""Exact planar registration error envelope for a fixed vertical pin command."""
import json

import numpy as np

from scripts.workcell_ring_center import CONTACT_SHA256, ROSTER, load, planes, read
from scripts.workcell_ring_screen import PARENT


def envelope(normals, support, offset, arm, yaw_rad, translation_m):
    """Return minimum gap and an attaining error over a yaw interval and disk."""
    if not (0 <= yaw_rad <= np.pi and 0 <= translation_m < np.inf):
        raise ValueError("Invalid uncertainty envelope")
    a = normals @ arm
    b = normals @ np.array([-arm[1], arm[0]])
    # Maximize a cos(t) + b sin(t) for each inward clearance constraint.
    theta = np.clip(np.arctan2(b, a), -yaw_rad, yaw_rad)
    loss = a * (np.cos(theta)-1) + b * np.sin(theta) + translation_m
    gaps = support - .00998 - normals @ offset - loss
    i = int(np.argmin(gaps))
    return float(gaps[i]), float(theta[i]), translation_m * normals[i]


def study():
    data = json.loads(read("workcell-ring-heights-400.json", PARENT))
    contacts = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    layer = load(read("workcell-bushing-collision-v1.glb", contacts["collision_sha256"]))
    origin, normals, support = planes(next(iter(layer.geometry.values())))
    offsets = {r["name"]:np.array(r["offset_xz_m"]) for r in data["rows"]
               if r["scene"] == "source" and r["method"] == "box"}
    if offsets.keys() != ROSTER:
        raise ValueError("Missing source datum")
    points = {k:layer.graph[k][0][[0,2],3]+origin+offsets[k] for k in sorted(offsets)}
    rows = []
    for scope in ("cell", "tray"):
        for k, point in points.items():
            pivot = np.mean([p for name,p in points.items() if scope=="cell" or
                             name.rsplit("-",1)[0]==k.rsplit("-",1)[0]], axis=0)
            gap, angle, shift = envelope(normals, support, offsets[k], point-pivot, .0001, .000005)
            rows.append(dict(scope=scope, name=k, gap_um=gap*1e6, yaw_rad=angle, shift_m=shift.tolist()))
    return dict(schema="daedalus.workcell_datum_budget.v1", source_sha256=data["source_sha256"],
                sections_sha256=PARENT, contacts_sha256=CONTACT_SHA256, yaw_limit_rad=.0001,
                translation_limit_m=.000005, rows=rows,
                scope="Source box targets. Independent external registration assumed at cell or tray "
                      "centroid. Per-site worst cases need not occur simultaneously.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
