"""Compare spatially registered APP color-target GLBs at fixed world probes."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

from scripts.evaluate_beta_texture import probe_rgb
from scripts.plan_app_input_controls import ROOT, read_pinned

PROBES = ((.13, .37, 0), (.67, .22, 0), (.29, .83, 0), (.81, .61, 0))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes():
    name = "color-target-16.glb"
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Color target source digest mismatch")
    return blob


def sample(blob, probes=PROBES):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    nodes = list(scene.graph.nodes_geometry)
    if len(nodes) != 1:
        return [{"status": "ambiguous_surface"} for _ in probes]
    transform, name = scene.graph[nodes[0]]
    mesh = scene.geometry[name].copy()
    mesh.apply_transform(transform)
    visual = mesh.visual
    texture = getattr(getattr(visual, "material", None), "baseColorTexture", None)
    if texture is None or getattr(visual, "uv", None) is None:
        return [{"status": "missing_texture_or_uv"} for _ in probes]
    image = texture.convert("RGB")
    return [probe_rgb(mesh, np.asarray(p), image) for p in probes]


def compare(output, tolerance):
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        raise ValueError("Tolerance must be an integer RGB level from 0 to 255")
    source = source_bytes()
    rows = []
    for point, ref, got in zip(PROBES, sample(source), sample(output), strict=True):
        delta = None
        if ref["status"] == got["status"] == "measured":
            delta = [b-a for a, b in zip(ref["rgb"], got["rgb"], strict=True)]
        rows.append(dict(position_m=point, source=ref, returned=got, delta_rgb=delta))
    paired = [r["delta_rgb"] for r in rows if r["delta_rgb"] is not None]
    worst = max((abs(x) for d in paired for x in d), default=None)
    status = ("review_incomplete" if len(paired) != len(PROBES) else
              "within_screen" if worst <= tolerance else "outside_screen")
    return dict(schema="daedalus.app_color_target.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), tolerance_rgb=tolerance, probes=rows,
                paired_probes=len(paired), max_channel_error=worst, status=status,
                scope="Raw encoded RGB nearest texel in a common world frame. No rendered or service qualification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tolerance", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(compare(args.output.read_bytes(), args.tolerance), indent=2, allow_nan=False))
