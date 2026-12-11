"""Replay the job 400 crown detector under a known XZ registration offset."""
import argparse
import json

import numpy as np

from scripts.measure_roller_background_transfer import DATA, crown_height_mm


def classify_interval(low, high, threshold, height_error_mm):
    """Each crown score can move by at most twice the per-pixel height error."""
    bound = 2 * height_error_mm
    return np.where(low - bound > threshold, "present",
                    np.where(high + bound <= threshold, "absent", "indeterminate"))


def evaluate(*, height_error_mm=None):
    if height_error_mm is not None and (not np.isfinite(height_error_mm) or height_error_mm < 0):
        raise ValueError("Height error must be finite and nonnegative")
    labels = [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        if data["site"].tolist() != [row["site"] for row in labels]:
            raise ValueError("Site ordering differs between images and section labels")
        hashes = {k: str(data[k + "_sha256"]) for k in ("source", "export")}
        if any(row[k + "_sha256"] != digest for row in labels for k, digest in hashes.items()):
            raise ValueError("Asset hash differs between images and section labels")
        intact = crown_height_mm(data["source_y_m"]).min()
        removed = crown_height_mm(data["removed_y_m"]).max()
        if removed >= intact:
            raise ValueError("Calibration controls overlap")
        threshold = float((intact + removed) / 2)
        export = data["export_y_m"]
        truth = np.array([row["retained_at_three_sections"] for row in labels])
        offsets = list(range(-8, 9))
        false_positive, false_negative = [], []
        score_rows = []
        for dz in offsets:
            fp, fn = [], []
            scores = []
            for dx in offsets:
                score = crown_height_mm(export, x_px=dx, z_px=dz)
                if height_error_mm is not None:
                    scores.append(score)
                present = score > threshold
                fp.append(int(np.count_nonzero(present & ~truth)))
                fn.append(int(np.count_nonzero(~present & truth)))
            if height_error_mm is not None:
                score_rows.append(scores)
            false_positive.append(fp)
            false_negative.append(fn)
        result = dict(job=400, sha256=hashes, pitch_m=float(data["pitch_m"]), threshold_mm=threshold,
                    world_x_px_columns=offsets, world_z_px_rows=offsets,
                    false_positive=false_positive, false_negative=false_negative)
        if height_error_mm is not None:
            grid = np.asarray(score_rows)
            windows = []
            for radius in (0, 4, 5, 6, 8):
                # All transverse X offsets; bound only the axial Z uncertainty.
                subset = grid[8-radius:9+radius]
                low, high = subset.min(axis=(0, 1)), subset.max(axis=(0, 1))
                decisions = classify_interval(low, high, threshold, height_error_mm)
                windows.append(dict(max_abs_z_px=radius, min_score_mm=low.tolist(),
                                    max_score_mm=high.tolist(), decisions=decisions.tolist()))
            result["uncertainty"] = dict(max_abs_x_px=8, height_error_mm=height_error_mm,
                                         sites=data["site"].tolist(), windows=windows)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height-error-mm", type=float,
                        help="Report per-site decisions over bounded position and height errors")
    args = parser.parse_args()
    print(json.dumps(evaluate(height_error_mm=args.height_error_mm), allow_nan=False))
