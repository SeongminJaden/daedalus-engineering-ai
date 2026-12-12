"""Use an overhead workbench silhouette to distinguish repeated tray layouts."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.localize_workcell_tray import detect
from scripts.measure_roller_visibility import first_hits


def silhouette(parts, x, z):
    hits = np.zeros(x.shape, dtype=bool)
    for mesh in parts:
        lo, hi = mesh.bounds
        if lo[2] <= z <= hi[2]:
            mask = ~hits & (lo[0] <= x) & (x <= hi[0])
            if mask.any():
                height, _ = first_hits([("", mesh)], 1, 1, x[mask], np.full(mask.sum(), z))
                hits[mask] = np.isfinite(height)
    return hits


def replay(geometry, evidence):
    hashes = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())["sha256"]
    centers = np.array([[x, -.62] for x in (.06, .33, .60, .87)])
    pitch = .005
    offsets = (np.arange(260) + .5 - 130)*pitch
    # Nominal bench width and center from prepare_complex_workcell.workcell.
    left, right = .58 - 1.32/2, .58 + 1.32/2
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Expected frozen job 400 input")
        parts = trimesh.load_scene(path, process=False).dump()
        for index, center in enumerate(centers):
            camera = center + np.array([.0073, -.0057])
            local = detect(parts, camera).mean(axis=0)
            positions = centers - local
            observed = silhouette(parts, camera[0]+offsets, camera[1])
            for width in (.210, .800, 1.300):
                crop = abs(offsets) < width/2
                candidates = []
                for i, pos in enumerate(positions):
                    x = pos[0] + offsets[crop]
                    visible = (left < x) & (x < right)
                    # Ignore rays within half a pixel of either predicted edge.
                    interior = np.minimum(abs(left-x), abs(right-x)) > pitch/2
                    if not np.any((visible != observed[crop]) & interior):
                        candidates.append(i)
                rows.append(dict(mesh=name, true_tray=index, width_mm=round(width*1000),
                                 occupied_rays=int(observed[crop].sum()), rays=int(crop.sum()),
                                 surviving_trays=candidates))
    return dict(job=400, mesh_sha256=hashes, motion_xz_mm=[7.3,-5.7], pitch_mm=5, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence), indent=2, allow_nan=False))
