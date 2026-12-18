"""Check a straight through-stroke at each nominal slot in the eight-blade louver."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.evaluate_app_louver import section
from scripts.measure_bin_rim_sweep import clip

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
HALF_WIDTH = .00475
HALF_HEIGHT = .040


def clipped_faces(triangles):
    for triangle in triangles:
        polygon = clip(triangle, 2, -HALF_HEIGHT, 1)
        if len(polygon):
            polygon = clip(polygon, 2, HALF_HEIGHT, -1)
        if len(polygon):
            yield polygon


def projections(triangles):
    """Each clipped triangle projects to a closed interval along X for unrestricted Y travel."""
    spans = [(p[:, 0].min(), p[:, 0].max()) for p in clipped_faces(triangles)]
    if not spans:
        raise ValueError("No faces in the gauge height band")
    return np.asarray(spans)


def evaluate(blob):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    spans = projections(mesh.triangles)
    slots = []
    for i in range(7):
        x = (i + .5) * .011
        separation = np.maximum(spans[:, 0] - x, x - spans[:, 1]).clip(min=0).min()
        margin = float(separation - HALF_WIDTH)
        slots.append(dict(slot=i, center_x_m=x, lateral_margin_mm=1000*margin, clear=margin > 0))
    return dict(sha256=sha256(blob).hexdigest(), bytes=len(blob),
                midspan_blades=section(blob, 0.)["blade_count"], slots=slots)


def archive(source, web):
    record = json.loads((ROOT / "louver-web-350.json").read_bytes())
    result = dict(schema="daedalus.louver_sweep.v1", width_mm=2e3*HALF_WIDTH, height_mm=2e3*HALF_HEIGHT,
                  motion="Full Y through-stroke at z=0. Touch counts as blocked.")
    for name, blob in (("source", source), ("returned", web)):
        if sha256(blob).hexdigest() != record[name]["sha256"]:
            raise ValueError(f"Unexpected job 350 {name} file")
        result[name] = evaluate(blob)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--archive", type=Path, nargs=2, metavar=("SOURCE", "WEB"))
    group.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    report = archive(*(p.read_bytes() for p in args.archive)) if args.archive else evaluate(args.candidate.read_bytes())
    print(json.dumps(report, indent=2, allow_nan=False))
