"""Compare a vertex-labelled reference strip with a returned mesh at fixed barycentric probes."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from prepare_label_strip import measure


def probe_colours(part, weights):
    if part.visual.kind == "vertex":
        colours = part.visual.vertex_colors[part.faces, :3]
        if not np.all(colours == colours[:, :1]):
            raise ValueError("Only flat vertex labels are supported")
        return np.repeat(colours[:, 0], len(weights), axis=0)
    if part.visual.kind != "texture" or part.visual.uv is None:
        raise ValueError("Expected vertex colours or a textured return with UV coordinates")
    image = part.visual.material.baseColorTexture
    if image is None:
        raise ValueError("Missing base-colour image")
    uv = (weights @ part.visual.uv[part.faces]).reshape(-1, 2)
    if not np.all((uv >= 0) & (uv < 1)):
        raise ValueError("Probe outside the texture")
    col, row = (uv * image.size).astype(int).T
    return np.asarray(image.convert("RGB"))[image.height - 1 - row, col]


def score(source, returned):
    reference = measure(source)
    palette = np.asarray(reference["unique_rgb_by_pad"], dtype=int)
    if palette.shape != (4, 1, 3) or len(np.unique(palette[:, 0], axis=0)) != 4:
        raise ValueError("Expected one distinct source colour per pad")
    palette = palette[:, 0]
    # One centroid, three near-edge points and three near-corner points.
    groups = {
        "centre": np.full((1, 3), 1 / 3),
        "edge": np.full((3, 3), 0.495) - 0.485 * np.eye(3),
        "corner": np.full((3, 3), 0.01) + 0.97 * np.eye(3),
    }
    report = dict(source_sha256=reference["sha256"], output_sha256=hashlib.sha256(returned).hexdigest())
    scene = trimesh.load_scene(io.BytesIO(returned), file_type="glb", process=False)
    parts = scene.dump()
    for name, weights in groups.items():
        confusion = np.zeros((4, 4), dtype=int)
        counts = np.zeros(4, dtype=int)
        exact = ties = 0
        for part in parts:
            x = (part.triangles[:, :, 0] @ weights.T).ravel()
            pad = np.rint(x / 0.03).astype(int)
            if not np.all((pad >= 0) & (pad < 4) & (np.abs(x - pad * 0.03) < 0.015)):
                raise ValueError("Probe outside the four pad regions")
            counts += np.bincount(pad, minlength=4)
            rgb = probe_colours(part, weights)
            distance = np.sum((rgb[:, None] - palette) ** 2, axis=2)
            exact += int(np.count_nonzero(distance[np.arange(len(pad)), pad] == 0))
            unique = (distance == distance.min(axis=1, keepdims=True)).sum(axis=1) == 1
            ties += int(np.count_nonzero(~unique))
            np.add.at(confusion, (pad[unique], distance[unique].argmin(axis=1)), 1)
        report[name] = dict(exact=exact, nearest=int(confusion.trace()), ties=ties,
                            probes=int(counts.sum()), confusion=confusion.tolist(),
                            probes_by_pad=counts.tolist(), missing_pads=np.flatnonzero(counts == 0).tolist())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("returned", type=Path)
    args = parser.parse_args()
    print(json.dumps(score(args.source.read_bytes(), args.returned.read_bytes()), indent=2))
