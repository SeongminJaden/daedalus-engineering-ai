"""Estimate near-surface pixel coverage with deterministic square subray grids."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_seam_normal import ANGLES, LAYOUTS, ROOT, controls_for_edges, opening
from scripts.workcell_seam_roll import SHIFTS, project, rays

PRIOR = "a33316c3649105652f0b8c25931298bec2ae798cf5f28caf76c8c976bf200313"
WIDTHS = (0, .5, 1, 1.5, 2, 3, 4)
MIN_CHANGE = .25


def coordinates(normal, n):
    offsets = (np.arange(n)+.5)/n - .5
    groups = []
    for angle in ANGLES:
        for layout in LAYOUTS.values():
            grid = [rays([(x+dx, z+dz) for x, z in layout], angle) for dx in offsets for dz in offsets]
            samples = np.stack(grid, axis=1)
            groups.extend(samples + normal*(shift*1e-6) for shift in SHIFTS)
    return np.stack(groups)


def coverage(mesh, center, coords):
    shape = coords.shape[:-1]
    depth, = project([mesh], mesh.faces, center, coords.reshape(-1, shape[-1], 2))
    return (np.abs(depth.reshape(shape)) <= 1e-6).mean(axis=-1)


def study():
    raw = (ROOT / "workcell-seam-width-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PRIOR:
        raise ValueError("Unexpected width controls")
    control = {(r["face"], r["width_um"]): r for r in json.loads(raw)["results"]}
    results = []
    for _, face, ref, normal, center in controls_for_edges():
        grids = {n: coordinates(normal, n) for n in (1, 4, 8)}
        backgrounds = {n: coverage(ref, center, coords) for n, coords in grids.items()}
        for width in WIDTHS:
            _, blob, mesh, _ = opening(ref, normal, width)
            record = control[face, width]
            if sha256(blob).hexdigest() != record["candidate_sha256"]:
                raise ValueError("Unexpected candidate")
            counts = {}
            for n, coords in grids.items():
                delta = np.abs(coverage(mesh, center, coords)-backgrounds[n])
                detected = (delta.max(axis=1) >= MIN_CHANGE).reshape(len(ANGLES), len(LAYOUTS), len(SHIFTS))
                counts[str(n)] = {name: int(detected[:, i].sum()) for i, name in enumerate(LAYOUTS)}
            results.append(dict(face=face, width_um=width, detections=counts))
    return dict(schema="daedalus.seam_footprint.v1", prior_sha256=PRIOR, minimum_change=MIN_CHANGE,
                near_depth_um=1, views_per_layout=len(ANGLES)*len(SHIFTS), results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
