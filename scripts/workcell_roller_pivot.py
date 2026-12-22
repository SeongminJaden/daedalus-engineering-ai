"""Offline roller drive control for flat and shared workcell representations."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_reuse import ROOT, load

PARENT = "d0de87083d5a6c12f2a4f59db62319a699796e38a62427a4080c484fc204993a"


def turn(points, pivot, degrees):
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    return (points - pivot) @ np.array([[c, s], [-s, c]]) + pivot


def study():
    raw = (ROOT / "workcell-reuse-001.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed shared workcell manifest")
    manifest = json.loads(raw)
    scenes = []
    for name, digest in (("complex-workcell-001", "source_sha256"), ("workcell-reuse-001", "sha256")):
        data = (ROOT / (name + ".glb")).read_bytes()
        if sha256(data).hexdigest() != manifest[digest]:
            raise ValueError("Changed workcell mesh")
        scenes.append(load(data))
    flat, shared = scenes
    rows = []
    peak = 0.
    for i in range(24):
        roller = f"roller-{i:02d}"
        # Stationary bearing centers come from the flat pin placements.
        pins = [flat.geometry[f"pin-{i:02d}-{end}"].bounds.mean(axis=0)[:2] for end in (0, 1)]
        if np.linalg.norm(pins[0] - pins[1]) > 1e-7:
            raise ValueError("Pin centers disagree")
        pivot = np.mean(pins, axis=0)
        tf, key = shared.graph[roller]
        if not np.array_equal(tf[:3, :3], np.eye(3)):
            raise ValueError("Expected translation only")
        offset = tf[:2, 3]
        local = shared.geometry[key].vertices[:, :2]
        center = shared.geometry[key].bounds.mean(axis=0)[:2]
        for angle in (.05, 1., 90.):
            expected = turn(flat.geometry[roller].vertices[:, :2], pivot, angle)
            correct = turn(local, pivot - offset, angle) + offset
            peak = max(peak, float(np.linalg.norm(expected - correct, axis=1).max()))
            # Negative control applies the world pivot to local vertices before placement.
            wrong = turn(center, pivot, angle) + offset
            right = turn(center, pivot - offset, angle) + offset
            rows.append(dict(roller=i, degrees=angle, offset_xy_m=offset.tolist(),
                             correct_axis_error_mm=float(np.linalg.norm(right - pivot) * 1000),
                             wrong_axis_error_mm=float(np.linalg.norm(wrong - pivot) * 1000)))
    return dict(schema="daedalus.roller_pivot.v1", parent_sha256=PARENT, cases=rows,
                peak_vertex_difference_um=peak * 1e6, limit_mm=.1,
                scope="Offline +Z drive about the flat pin axis. Fixed pin centers, illustrative "
                "0.1 mm radial alignment criterion. Wrong transform is injected locally. "
                "No service output, bearing fit or physical motion measured.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
