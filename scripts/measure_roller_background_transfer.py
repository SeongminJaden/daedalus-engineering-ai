"""Replay the job 400 relief detector on job 405 with a variable backing plane."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_workcell_pin_relief import evaluate, relief_mm

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def crown_height_mm(patches, *, x_px=0, z_px=0):
    """Median central height above a 4 mm half-chord, for aligned 0.5 mm pixels."""
    if patches.shape[-2:] != (32, 48):
        raise ValueError("Expected a 32 by 48 patch")
    if not (-15 <= x_px <= 15 and -14 <= z_px <= 14):
        raise ValueError("Shifted crown samples fall outside the stored patch")
    # Array rows run opposite to world Z.
    centre, left, right = (patches[..., 14-z_px:18-z_px, start+x_px:start+x_px+2].mean(axis=-1)
                           for start in (23, 15, 31))
    if not all(np.isfinite(strip).all() for strip in (centre, left, right)):
        raise ValueError("All crown samples must have finite heights")
    return np.median(centre - (left + right) / 2, axis=-1) * 1000


def compare(directory, *, crown=False):
    from scripts.measure_roller_visibility import depth_map, load_inputs

    calibration = evaluate(DATA / "workcell-web-400-pin-rasters.npz",
                           DATA / "workcell-web-400-pin-retention.jsonl")
    threshold = calibration["threshold_mm"]
    score_fn, score_key = relief_mm, "relief_mm"
    workcell = None
    if crown:
        score_fn, score_key = crown_height_mm, "crown_height_mm"
        with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
            positive = float(score_fn(data["source_y_m"]).min())
            negative = float(score_fn(data["removed_y_m"]).max())
            if negative >= positive:
                raise ValueError("Crown control scores overlap")
            threshold = (positive + negative) / 2
            labels = [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
            truth = np.array([row["retained_at_three_sections"] for row in labels])
            scores = score_fn(data["export_y_m"])
            workcell = dict(intact_control_min_mm=positive, removed_control_max_mm=negative,
                            retained_scores_mm=scores[truth].tolist(), absent_max_mm=float(scores[~truth].max()),
                            false_positive=int(sum((scores > threshold) & ~truth)),
                            false_negative=int(sum((scores <= threshold) & truth)))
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
            scores = [float(score_fn(np.where(finite, image, h / 1000))) for h in heights_mm]
            sites.append(dict(site=site, condition=condition, no_hit_pixels=int((~finite).sum()),
                              **{score_key: scores}, predicted_present=[s > threshold for s in scores]))
    result = dict(calibration_job=400, geometry_job=405, sha256=hashes, threshold_mm=threshold,
                pitch_mm=.5, shape_rows_cols=[32, 48], backing_plane_world_y_mm=heights_mm, sites=sites)
    if crown:
        result["workcell"] = workcell
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--crown", action="store_true", help="Measure pin curvature at its expected axis")
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, crown=args.crown), indent=2, allow_nan=False))
