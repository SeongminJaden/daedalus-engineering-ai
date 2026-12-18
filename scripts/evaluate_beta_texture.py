"""Sample a single textured surface at interior probes using nearest raw RGB texels."""
import argparse
import json
from pathlib import Path

import numpy as np

if __package__:
    from .compare_beta_sections import read_mesh
else:
    from compare_beta_sections import read_mesh


def probe_rgb(mesh, point, image):
    hits = []
    for face in mesh.faces:
        triangle = mesh.vertices[face]
        edges = (triangle[1:] - triangle[0]).T
        uv_weights, _, rank, _ = np.linalg.lstsq(edges, point - triangle[0], rcond=None)
        weights = np.r_[1 - uv_weights.sum(), uv_weights]
        if rank < 2 or weights.min() <= 1e-12 or np.linalg.norm(weights @ triangle - point) > 1e-9:
            continue
        u, v = weights @ mesh.visual.uv[face]
        if not (0 < u < 1 and 0 < v < 1):
            return {"status": "unsupported_uv_range"}
        x, y = int(u * image.width), int((1 - v) * image.height)
        hits.append(image.getpixel((x, y)))
    if len(hits) != 1:
        return {"status": "no_unique_interior_hit", "hits": len(hits)}
    return {"status": "measured", "rgb": hits[0]}


def evaluate(path, positions):
    mesh, digest = read_mesh(path)
    material = getattr(mesh.visual, "material", None)
    texture = getattr(material, "baseColorTexture", None)
    result = {"sha256": digest, "probes": []}
    if texture is None or getattr(mesh.visual, "uv", None) is None:
        result["status"] = "missing_texture_or_uv"
        return result
    image = texture.convert("RGB")
    for point in positions:
        result["probes"].append({"position_m": point, **probe_rgb(mesh, point, image)})
    result["status"] = "measured" if all(p["status"] == "measured" for p in result["probes"]) else "review"
    return result


def compare(reference, candidate, positions):
    source = evaluate(reference, positions)
    result = evaluate(candidate, positions)
    rows = []
    paired = 0
    for index, point in enumerate(positions):
        a = source["probes"][index] if source["probes"] else {"status": source["status"]}
        b = result["probes"][index] if result["probes"] else {"status": result["status"]}
        row = {"position_m": point, "source": a, "candidate": b}
        if a["status"] == b["status"] == "measured":
            row["delta_rgb"] = [v - u for u, v in zip(a["rgb"], b["rgb"], strict=True)]
            paired += 1
        rows.append(row)
    return {"source_sha256": source["sha256"], "candidate_sha256": result["sha256"],
            "requested_probes": len(positions), "paired_probes": paired, "probes": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--reference", type=Path, help="Compare with this source GLB at the same positions")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    positions = manifest["positions_m"]
    if not positions or not all(len(p) == 3 and np.isfinite(p).all() for p in positions):
        parser.error("Expected finite XYZ probe positions in metres")
    report = (compare(args.reference, args.glb, positions) if args.reference
              else evaluate(args.glb, positions))
    if args.reference and "source_sha256" in manifest and report["source_sha256"] != manifest["source_sha256"]:
        parser.error("Reference GLB hash differs from the measurement manifest")
    print(json.dumps(report, indent=2, allow_nan=False))
