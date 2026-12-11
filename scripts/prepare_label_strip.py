"""Generate and inspect four spatial labels encoded as glTF vertex colours."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def build(order):
    pads = []
    for index, colour in enumerate(order):
        pad = trimesh.creation.box(extents=[0.02, 0.02, 0.004])
        pad.apply_translation([0.03 * index, 0, 0])
        pad.visual.vertex_colors = colour
        pads.append(pad)
    return trimesh.util.concatenate(pads).export(file_type="glb")


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    parts = scene.dump()
    if all(part.visual.kind == "texture" for part in parts):
        samples = [[] for _ in range(4)]
        for part in parts:
            image = part.visual.material.baseColorTexture
            if image is None or part.visual.uv is None:
                raise ValueError("Expected a base-colour image and UV coordinates")
            uv = part.visual.uv[part.faces].mean(axis=1)
            if not np.all((uv >= 0) & (uv < 1)):
                raise ValueError("Expected centroid UVs inside the texture")
            pixels = np.asarray(image.convert("RGB"))
            rows = image.height - 1 - (uv[:, 1] * image.height).astype(int)
            columns = (uv[:, 0] * image.width).astype(int)
            for x, rgb in zip(part.triangles_center[:, 0], pixels[rows, columns]):
                pad = round(x / 0.03)
                if not 0 <= pad < 4 or abs(x - pad * 0.03) >= 0.015:
                    raise ValueError("Triangle outside the four pad regions")
                samples[pad].append(rgb.tolist())
        return dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                    visual_kind="texture", counts=list(map(len, samples)),
                    centroid_rgb_by_pad=[np.unique(pad, axis=0).tolist() for pad in samples])
    mesh = scene.to_geometry()
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                  triangles=len(mesh.faces), visual_kind=mesh.visual.kind)
    if mesh.visual.kind != "vertex":
        return result
    labels = []
    for centre in np.arange(4) * 0.03:
        region = np.abs(mesh.vertices[:, 0] - centre) < 0.015
        colours = np.unique(mesh.visual.vertex_colors[region, :3], axis=0)
        labels.append(colours.tolist())
    result["unique_rgb_by_pad"] = labels
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path)
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes())))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        palette = [[255, 0, 0, 255], [0, 255, 0, 255], [0, 0, 255, 255], [255, 255, 0, 255]]
        for name, order in (("labels", palette), ("reversed", palette[::-1])):
            blob = build(order)
            record = measure(blob)
            if record.get("unique_rgb_by_pad") != [[rgba[:3]] for rgba in order]:
                raise ValueError(f"Unexpected vertex colours in {name}")
            (args.output / f"{name}.glb").write_bytes(blob)
            print(name, json.dumps(record))
