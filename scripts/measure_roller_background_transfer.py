"""Replay the job 400 relief detector on job 405 with a variable backing plane."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_workcell_pin_relief import evaluate, relief_mm
from scripts.measure_roller_visibility import depth_map, load_inputs

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def compare(directory):
    calibration = evaluate(DATA / "workcell-web-400-pin-rasters.npz",
                           DATA / "workcell-web-400-pin-retention.jsonl")
    threshold = calibration["threshold_mm"]
    meshes, hashes = load_inputs(directory)
    expected = json.loads((DATA / "roller-web-405-visibility.json").read_text())["sha256"]
    if hashes != expected:
        raise ValueError("Geometry differs from the archived job 405 pair")
    heights_mm = [740, 760, 762, 763, 765, 775]
    sites = []
    for side, z in enumerate((.0025, -.4025)):
        site = f"pin-12-{side}"
        without = [(name, m) for name, m in meshes["source"] if name != site]
        if len(without) + 1 != len(meshes["source"]):
            raise ValueError(f"Expected exactly one source pin at {site}")
        for condition, parts in (("source", meshes["source"]), ("removed", without),
                                 ("export", meshes["export"])):
            image, _ = depth_map(parts, [.6, .78, z], 1, 1)
            finite = np.isfinite(image)
            if not finite.any() or image[finite].min() * 1000 <= max(heights_mm):
                raise ValueError("Backing-plane sweep must stay below every observed surface")
            scores = [float(relief_mm(np.where(finite, image, h / 1000))) for h in heights_mm]
            sites.append(dict(site=site, condition=condition, no_hit_pixels=int((~finite).sum()),
                              relief_mm=scores, predicted_present=[s > threshold for s in scores]))
    return dict(calibration_job=400, geometry_job=405, sha256=hashes, threshold_mm=threshold,
                pitch_mm=.5, shape_rows_cols=[32, 48], backing_plane_world_y_mm=heights_mm, sites=sites)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2, allow_nan=False))
