"""Depth-only inspection at nominal axle coordinates with axial registration error."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_workcell_pin_depth_map import local_parts
from scripts.measure_roller_visibility import depth_map


def inspect(directory):
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                            / "workcell-web-400-pin-bank-depth.json").read_text())
    result = dict(job=400, pitch_mm=.5, roi_pixels=[4, 4], threshold_world_y_mm=760,
                  criterion="strict majority above threshold", offset_axis="world Z")
    for key, filename in (("source", "workcell.glb"), ("removed_control", "workcell.glb"),
                          ("export", "workcell_glb.low.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != reference["hashes"]["source" if key == "removed_control" else key]:
            raise ValueError("Unexpected workcell GLB")
        scene = trimesh.load_scene(path, process=False)
        offsets = range(-8, 9)
        rows = {k: dict(offset_mm=.5*k, false_present=[], false_absent=[]) for k in offsets}
        for site in reference["sites"]:
            target = site["target_m"]
            xz = np.array(target)[[0, 2]]
            parts = local_parts(scene, xz)
            if key == "removed_control":
                parts = [(name, mesh) for name, mesh in parts if name != site["pin"]]
            heights, _ = depth_map(parts, target, 1, 1)
            expected = key == "source" or (key == "export" and site["section_trace_at_three_stations"])
            for k in offsets:
                # Rows increase toward negative Z. At zero offset the 4x4
                # footprint straddles the target, centred between four pixels.
                roi = heights[14-k:18-k, 22:26]
                if roi.shape != (4, 4) or not np.isfinite(roi).all():
                    raise ValueError("Inspection region extends beyond valid depth")
                present = np.count_nonzero(roi > .760) > roi.size / 2
                if present != expected:
                    rows[k]["false_present" if present else "false_absent"].append(site["pin"])
        result[key] = dict(sha256=digest, sites=len(reference["sites"]), offsets=list(rows.values()))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.directory), indent=2, allow_nan=False))
