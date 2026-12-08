"""Compare Y/Z envelopes of hollow-section GLBs on three source-aligned X planes.

Inputs must share the same metre-scale coordinate frame. Offsets describe the
bounding rectangles of the contours, not pointwise thickness on curved faces.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def read_mesh(path):
    data = path.read_bytes()
    mesh = trimesh.load_scene(io.BytesIO(data), file_type="glb").to_mesh()
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError(f"Invalid triangle mesh in {path}")
    return mesh, hashlib.sha256(data).hexdigest()


def envelopes(mesh, x):
    section = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    if section is None:
        return {"status": "missing_section"}
    boxes = []
    for entity in section.entities:
        points = section.vertices[entity.points]
        if not np.array_equal(points[0], points[-1]):
            return {"status": "open_contour"}
        yz = points[:, 1:] * 1000
        boxes.append((yz.min(axis=0), yz.max(axis=0)))
    if len(boxes) != 2:
        return {"status": "unexpected_contour_count", "count": len(boxes)}
    boxes.sort(key=lambda box: np.prod(box[1] - box[0]))
    (lo, hi), (outer_lo, outer_hi) = boxes
    if np.any(lo <= outer_lo) or np.any(hi >= outer_hi):
        return {"status": "non_nested_envelopes"}
    return {"status": "measured", "outer_yz_mm": (outer_hi - outer_lo).tolist(),
            "opening_yz_mm": (hi - lo).tolist(),
            "offsets_ymin_zmin_ymax_zmax_mm": np.r_[lo - outer_lo, outer_hi - hi].tolist()}


def compare(source, variant):
    reference, source_hash = read_mesh(source)
    candidate, variant_hash = read_mesh(variant)
    rows = []
    for fraction in (0.25, 0.5, 0.75):
        x = reference.bounds[0, 0] + fraction * reference.extents[0]
        a, b = envelopes(reference, x), envelopes(candidate, x)
        row = {"fraction": fraction, "x_m": float(x), "source": a, "variant": b}
        if a["status"] == b["status"] == "measured":
            row["delta"] = {k: (np.asarray(b[k]) - a[k]).tolist() for k in a if k != "status"}
        rows.append(row)
    return {"source_sha256": source_hash, "variant_sha256": variant_hash, "sections": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("variant", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.variant), indent=2, allow_nan=False))
