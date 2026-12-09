"""Verify the two published probe protocols against the input and WEB job 348 export."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

from evaluate_beta_texture import probe_rgb


DATA = Path(__file__).resolve().parents[1] / "docs" / "physical_ai"


def verify(blob, record):
    if hashlib.sha256(blob).hexdigest() != record["sha256"]:
        raise ValueError("Input digest differs from the job record")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
    transform, geometry = scene.graph.get("inspection-target")
    target = scene.geometry[geometry].copy()
    target.apply_transform(transform)
    if np.ptp(target.vertices[:, 2]) > 1e-10:
        raise ValueError("Inspection target is not horizontal")
    image = target.visual.material.baseColorTexture.convert("RGB")
    if list(image.size) != record["image_px"]:
        raise ValueError("Target texture dimensions differ")
    for mode, z in [("frozen", .0151), ("target_plane", float(target.vertices[0, 2]))]:
        samples = []
        for i in range(32):
            point = np.array([-.032 + (i + .37) * .002, .00061, z])
            hit = probe_rgb(target, point, image)
            if hit["status"] == "measured":
                samples.append(hit["rgb"][0])
            elif hit.get("hits") != 0:
                raise ValueError(f"Unexpected probe result: {hit}")
        crossings = int(np.count_nonzero(np.diff(np.array(samples) >= 128))) if len(samples) == 32 else None
        measured = dict(z_m=z, resolved=len(samples), red_samples=samples, threshold_crossings=crossings)
        if measured != record["probes"][mode]:
            raise ValueError(f"Mismatch with archived {mode} measurements")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("returned", type=Path, help="The downloaded job 348 GLB, decoded with DracoPy 2.2.0")
    args = parser.parse_args()
    records = json.loads((DATA / "inspection-stage-web-348.json").read_text())["measurements"]
    with zipfile.ZipFile(DATA / "inspection-stage-001.zip") as archive:
        verify(archive.read("inspection-stage.glb"), records["source"])
    verify(args.returned.read_bytes(), records["returned"])
    print("Both probe protocols match for the source and returned target.")
