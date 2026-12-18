"""Symmetric yaw allowance for a straight stroke through the mid-plane of each slot."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.louver_sweep import HALF_WIDTH, ROOT, clipped_faces


def limit(faces, center):
    # Check whole faces at zero yaw, including those straddling the stroke axis.
    for face in faces:
        if face[:, 0].min() <= center + HALF_WIDTH and face[:, 0].max() >= center - HALF_WIDTH:
            return 0.
    x, y = np.abs(np.vstack(faces)[:, :2] - [center, 0]).T
    # Until first contact each face stays on its original side. Across both
    # signs of yaw the closest projected vertex satisfies x cos(a) - y sin(a) = w.
    angle = np.arccos(HALF_WIDTH / np.hypot(x, y)) - np.arctan2(y, x)
    return float(np.rad2deg(angle.min()))


def evaluate(blob):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    faces = list(clipped_faces(mesh.triangles))
    if not faces or not all(np.isfinite(f).all() for f in faces):
        raise ValueError("Expected finite faces within the gauge height")
    limits = [limit(faces, (i + .5) * .011) for i in range(7)]
    return dict(sha256=hashlib.sha256(blob).hexdigest(), first_contact_deg=limits,
                clear_at_006_deg=sum(a > .06 for a in limits),
                clear_at_008_deg=sum(a > .08 for a in limits))


def archive(source, web):
    ref = json.loads((ROOT / "louver-web-350.json").read_bytes())
    report = dict(schema="daedalus.louver_yaw.v1", pivot_y_m=0., gauge_mm=[9.5, 80],
                  scope="First contact over either yaw sign. Missing blades require separate checks.")
    for key, blob in (("source", source), ("returned", web)):
        if hashlib.sha256(blob).hexdigest() != ref[key]["sha256"]:
            raise ValueError(f"Unexpected job 350 {key} file")
        report[key] = evaluate(blob)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--archive", type=Path, nargs=2)
    group.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    report = archive(*(p.read_bytes() for p in args.archive)) if args.archive else evaluate(args.candidate.read_bytes())
    print(json.dumps(report, indent=2, allow_nan=False))
