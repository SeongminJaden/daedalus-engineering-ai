"""Use an overhead workbench silhouette to distinguish repeated tray layouts."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.localize_workcell_tray import detect
from scripts.measure_roller_visibility import first_hits


def silhouette(parts, x, z, *, heights=False):
    hits = np.zeros(x.shape, dtype=bool)
    depth = np.full(x.shape, -np.inf)
    for mesh in parts:
        lo, hi = mesh.bounds
        if lo[2] <= z <= hi[2]:
            mask = (lo[0] <= x) & (x <= hi[0])
            if not heights:
                mask &= ~hits
            if mask.any():
                height, _ = first_hits([("", mesh)], 1, 1, x[mask], np.full(mask.sum(), z))
                hits[mask] |= np.isfinite(height)
                depth[mask] = np.maximum(depth[mask], height)
    return depth if heights else hits


def match(positions, offsets, observed, left, right, pitch):
    candidates = []
    for i, pos in enumerate(positions):
        x = pos[0] + offsets
        visible = (left < x) & (x < right)
        # Ignore rays within half a pixel of either predicted edge.
        interior = np.minimum(abs(left-x), abs(right-x)) > pitch/2
        if not np.any((visible != observed) & interior):
            candidates.append(i)
    return candidates


def replay(geometry, evidence, *, background=False):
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
            if background:
                depth = silhouette(parts, camera[0]+offsets, camera[1], heights=True)
                for height in (0., .700):
                    # An infinite, horizontal background is visible on every miss.
                    with_plane = np.maximum(depth, height)
                    threshold = (height+.740)/2
                    valid = np.isfinite(with_plane)
                    mask = with_plane > threshold
                    rows.append(dict(mesh=name, true_tray=index, background_m=height,
                        cutoff_m=threshold, valid_rays=int(valid.sum()),
                        raw_validity_candidates=match(positions, offsets, valid, left, right, pitch),
                        height_candidates=match(positions, offsets, mask, left, right, pitch),
                        bias_replay=[dict(bias_mm=bias, candidates=match(positions, offsets,
                            with_plane + bias/1000 > threshold, left, right, pitch))
                            for bias in (-21, -19, 19, 21)] if height == .700 else [],
                        classification_margin_mm=1000*float(np.min(abs(with_plane-threshold)))))
                continue
            observed = silhouette(parts, camera[0]+offsets, camera[1])
            for width in (.210, .800, 1.300):
                crop = abs(offsets) < width/2
                candidates = match(positions, offsets[crop], observed[crop], left, right, pitch)
                rows.append(dict(mesh=name, true_tray=index, width_mm=round(width*1000),
                                 occupied_rays=int(observed[crop].sum()), rays=int(crop.sum()),
                                 surviving_trays=candidates))
    return dict(job=400, mesh_sha256=hashes, motion_xz_mm=[7.3,-5.7], pitch_mm=5, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--background", action="store_true", help="Compare validity and height segmentation against two background planes")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, background=args.background), indent=2, allow_nan=False))
