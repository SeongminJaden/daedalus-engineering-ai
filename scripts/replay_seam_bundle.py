"""Replay the frozen diagnostic bundle without source geometry or generator code."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PIN = "1d2bf1ed248679a633ff96ad1c2893ea82a155c822f6d16a927a53393eb10e27"


def checked(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path.name}")
    return raw


def samples(spec, view):
    w, h = spec["frame_size"]
    n = spec["subrays_per_side"]
    centers = np.array([(x+.5-w/2+dx, h/2-z-.5+dz) for dx, dz in view["offsets_pixels"]
                        for z in range(h) for x in range(w)])
    grid = (np.indices((n, n)).reshape(2, -1).T + .5) / n - .5
    angle = np.radians(view["roll_deg"])
    c, s = np.cos(angle), np.sin(angle)
    local = (centers[:, None] + grid) @ [[c, s], [-s, c]]
    return local * spec["pixel_pitch_m"] + view["camera_center_xz_m"]


def foreground(mesh, rays, plane, tolerance):
    """Resolve the nearest +Y intersection by solving each projected triangle."""
    points = rays.reshape(-1, 2)
    triangles = mesh.triangles
    xz = triangles[:, :, [0, 2]]
    keep = ((xz.max(axis=1) >= points.min(axis=0)) &
            (xz.min(axis=1) <= points.max(axis=0))).all(axis=1)
    nearest = np.full(len(points), np.inf)
    for tri in triangles[keep]:
        origin = tri[0]
        edges = tri[1:] - origin
        matrix = edges[:, [0, 2]]
        if abs(np.linalg.det(matrix)) < 1e-18:
            continue
        weights = (points - origin[[0, 2]]) @ np.linalg.inv(matrix)
        inside = (weights >= -1e-10).all(axis=1) & (weights.sum(axis=1) <= 1+1e-10)
        y = origin[1] + weights[inside] @ edges[:, 1]
        nearest[inside] = np.minimum(nearest[inside], y)
    return (abs(nearest-plane) <= tolerance).reshape(rays.shape[:-1]).mean(axis=1)


def load_bundle(directory):
    spec = json.loads(checked(ROOT / "workcell-seam-diagnostics-v1.json", PIN))
    blobs = {name: checked(directory / name, digest) for name, digest in spec["files"].items()}
    meshes = {name: trimesh.load_mesh(BytesIO(raw), file_type="glb", process=False)
              for name, raw in blobs.items()}
    return spec, meshes


def replay(directory):
    spec, meshes = load_bundle(directory)
    rows = []
    for view in spec["views"]:
        rays = samples(spec, view)
        images = [foreground(meshes[c["file"]], rays, view["plane_y_m"], spec["near_depth_um"]*1e-6)
                  for c in view["cases"]]
        for case, image in zip(view["cases"], images, strict=True):
            delta = abs(image-images[0])
            peak = float(delta.max())
            hit = peak >= spec["minimum_change"]
            if peak != case["sampled_fraction"] or hit != case["detected"]:
                raise ValueError(f"Replay diverged at {view['view_id']} for {case['file']}")
            rows.append(dict(view=view["view_id"], file=case["file"], peak=peak, detected=hit,
                             affected_pixels=int(np.count_nonzero(delta >= spec["minimum_change"]))))
    return dict(schema="daedalus.seam_replay.v1", manifest_sha256=PIN, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(replay(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
