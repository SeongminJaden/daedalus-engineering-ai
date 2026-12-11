"""Compare axial gauge entry on job 409 triangles and local convex collision proxies."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

import trimesh

from scripts.measure_bin_rim_sweep import clip


def first_contact_z_mm(parts, width_mm, offset_x_mm=0.):
    """First surface met by an 8 mm thick gauge face advancing along +Z."""
    half_width = width_mm / 2000
    x = offset_x_mm / 1000
    bounds = ((0, x-half_width, 1), (0, x+half_width, -1), (1, -.004, 1), (1, .004, -1))
    contact = None
    for part in parts:
        for polygon in part.triangles:
            for axis, bound, sign in bounds:
                polygon = clip(polygon, axis, bound, sign)
                if not len(polygon):
                    break
            if len(polygon):
                z = float(polygon[:, 2].min() * 1000)
                contact = z if contact is None else min(contact, z)
    return contact


def entry(blob, offset_x_mm=0.):
    parts = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).dump()
    if len(parts) != 2:
        raise ValueError("Expected one world-space mesh per jaw")
    hulls = [p.convex_hull for p in parts]
    return {str(width): dict(mesh_z_mm=first_contact_z_mm(parts, width, offset_x_mm),
                             hull_z_mm=first_contact_z_mm(hulls, width, offset_x_mm)) for width in (29, 32)}


def measure(directory, offset_x_mm=0.):
    if not math.isfinite(offset_x_mm):
        raise ValueError("Gauge offset must be finite")
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                            / "mirrored-jaws-web-409.json").read_text())
    result = dict(job=409, gauge_thickness_y_mm=8, approach="+Z, centred on x=y=0",
                  null_result="no triangle in the swept gauge footprint")
    if offset_x_mm:
        result.update(approach="+Z, centred on y=0", gauge_center_x_mm=offset_x_mm)
    for key, name in (("source", "mirrored.glb"), ("export", "mirrored.low.glb")):
        blob = (directory / name).read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        if digest != reference[key]["sha256"]:
            raise ValueError(f"Unexpected {key} geometry")
        result[key] = dict(sha256=digest, by_gauge_width_mm=entry(blob, offset_x_mm))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--offset-x-mm", type=float, default=0., help="Signed lateral displacement of the gauge centre")
    args = parser.parse_args()
    print(json.dumps(measure(args.directory, args.offset_x_mm), indent=2, allow_nan=False))
