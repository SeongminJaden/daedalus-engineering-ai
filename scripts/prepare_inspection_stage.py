"""Build a synthetic inspection stage and measure a checker at fixed world positions."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from evaluate_beta_texture import probe_rgb
from prepare_app_workcell import box, panel, rod


def build(degraded=False):
    scene = trimesh.Scene()
    parts = {"base": box((.16, .12, .01), (0, 0, .005)),
             "camera-post": rod((-.065, 0, .01), (-.065, 0, .145), .005),
             "camera-bracket": box((.08, .012, .008), (-.03, 0, .145)),
             "camera-body": box((.03, .025, .02), (0, 0, .131)),
             "lens": rod((0, 0, .11), (0, 0, .121), .008),
             "target-carrier": box((.074, .074, .005), (0, 0, .0125))}
    surfaces, _ = panel(4, False)
    target = surfaces[0]
    target.apply_scale(.064)
    target.apply_translation((-.032, -.032, .0151))
    if degraded:
        image = target.visual.material.image.resize((16, 16), Image.Resampling.BOX)
        target.visual.material.image = image
    parts["inspection-target"] = target
    for name, mesh in parts.items():
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
    # Use world coordinates even if the exporter has changed the node transforms.
    meshes = scene.dump()
    samples = []
    for i in range(32):
        position = np.array([-.032 + (i + .37) * .002, .00061, .0151])
        hits = []
        for mesh in meshes:
            material = getattr(mesh.visual, "material", None)
            image = getattr(material, "baseColorTexture", None)
            if image is not None:
                hit = probe_rgb(mesh, position, image.convert("RGB"))
                if hit["status"] == "measured":
                    hits.append(hit["rgb"][0])
                elif hit.get("hits", 0) or hit["status"] == "unsupported_uv_range":
                    raise ValueError(f"Ambiguous texture sample at {position}")
        if len(hits) != 1:
            raise ValueError(f"Expected one textured surface at {position}, found {len(hits)}")
        samples.append(hits[0])
    return dict(sha256=hashlib.sha256(blob).hexdigest(), red_samples=samples,
                red_range=max(samples) - min(samples),
                threshold_crossings=int(np.count_nonzero(np.diff(np.array(samples) >= 128))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path, help="Measure an existing GLB instead of building inputs")
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes()), indent=2))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        records = {}
        for name, degraded in [("inspection-stage", False), ("local-downsample-control", True)]:
            blob = build(degraded)
            record = measure(blob)
            expected = (0, 0) if degraded else (255, 31)
            if (record["red_range"], record["threshold_crossings"]) != expected:
                raise ValueError(f"Unexpected baseline for {name}: {record}")
            (args.output / f"{name}.glb").write_bytes(blob)
            records[name] = record
        print(json.dumps(records, indent=2))
