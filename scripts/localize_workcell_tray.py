"""Recover camera XZ translation from an unlabelled overhead tray depth mask."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import label
import trimesh

from scripts.measure_roller_visibility import first_hits


def detect(parts, camera, pitch=.002, width=106):
    offsets = (np.arange(width) + .5 - width/2) * pitch
    x, z = np.meshgrid(camera[0] + offsets, camera[1] + offsets)
    occupied = np.zeros(x.shape, dtype=bool)
    threshold = .770
    for mesh in parts:
        lo, hi = mesh.bounds
        if hi[1] < threshold:
            continue
        roi = (x >= lo[0]) & (x <= hi[0]) & (z >= lo[2]) & (z <= hi[2])
        if roi.any():
            height, _ = first_hits([("", mesh)], 1, 1, x[roi], z[roi])
            occupied[roi] |= height > threshold
    components, count = label(occupied)
    landmarks = []
    for i in range(1, count+1):
        ys, xs = np.where(components == i)
        if xs.min() == 0 or ys.min() == 0 or xs.max() == width-1 or ys.max() == width-1:
            continue
        if 100 <= len(xs) <= 260:
            landmarks.append([offsets[xs].mean(), offsets[ys].mean()])
    if len(landmarks) != 9:
        raise ValueError(f"Expected nine complete landmarks, found {len(landmarks)}")
    return np.array(landmarks)


def replay(geometry, evidence):
    hashes = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())["sha256"]
    # Four CAD tray centers share the same nine-site pattern.
    centers = np.array([[x, -.62] for x in (.06, .33, .60, .87)])
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Unexpected workcell geometry")
        parts = trimesh.load_scene(path, process=False).dump()
        for motion in ([0, 0], [7.3, -5.7], [-6.5, 4.1]):
            camera = centers[3] + np.array(motion)/1000
            points = detect(parts, camera)
            hypotheses = centers - points.mean(axis=0)
            centered = points - points.mean(axis=0)
            pattern = np.array([[x,z] for x in (-.07, 0, .07) for z in (-.07, 0, .07)])
            distances = np.linalg.norm(centered[:,None,:] - pattern, axis=2)
            if len(set(distances.argmin(axis=1))) != 9:
                raise ValueError("Landmarks do not uniquely match the local CAD pattern")
            rows.append(dict(mesh=name, motion_xz_mm=motion, landmarks=len(points),
                             local_error_mm=1000*np.linalg.norm(hypotheses[3]-camera),
                             pattern_rms_mm=1000*np.sqrt(np.mean(distances.min(axis=1)**2)),
                             camera_hypotheses_xz_m=hypotheses.tolist()))
    return dict(job=400, mesh_sha256=hashes, pitch_mm=2, image_width_px=106,
                height_threshold_m=.770, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence), indent=2, allow_nan=False))
