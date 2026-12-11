"""Evaluate a calibrated patch-height statistic on the archived job 400 rasters."""
import json
from pathlib import Path

import numpy as np


def relief_mm(patches):
    """Return the lower-quartile height above the fifth percentile, per patch."""
    low, quartile = np.percentile(patches, [5, 25], axis=(-2, -1))
    return 1000 * (quartile - low)


def evaluate(archive, labels):
    rows = [json.loads(line) for line in labels.read_text().splitlines()]
    with np.load(archive, allow_pickle=False) as data:
        if data["site"].tolist() != [r["site"] for r in rows]:
            raise ValueError("Site ordering differs between images and labels")
        for asset in ("source", "export"):
            if {r[f"{asset}_sha256"] for r in rows} != {str(data[f"{asset}_sha256"])}:
                raise ValueError(f"Different {asset} geometry")
        source, removed, export = (data[k] for k in ("source_y_m", "removed_y_m", "export_y_m"))
        if not all(np.isfinite(a).all() for a in (source, removed, export)):
            raise ValueError("This protocol requires complete height images")
        positive = float(relief_mm(source).min())
        negative = float(relief_mm(removed).max())
        if positive <= negative:
            raise ValueError("Control scores overlap")
        threshold = (positive + negative) / 2
        truth = np.array([r["retained_at_three_sections"] for r in rows])
        results = []
        for trim in range(16):
            crop = slice(trim, -trim or None)
            score = relief_mm(export[:, crop, crop])
            prediction = score > threshold
            results.append(dict(trim_pixels_each_edge=trim,
                                true_positive=int(sum(prediction & truth)),
                                false_positive=int(sum(prediction & ~truth)),
                                true_negative=int(sum(~prediction & ~truth)),
                                false_negative=int(sum(~prediction & truth))))
    return dict(source_min_mm=positive, removal_max_mm=negative,
                threshold_mm=threshold, export_results=results)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    print(json.dumps(evaluate(root / "workcell-web-400-pin-rasters.npz",
                              root / "workcell-web-400-pin-retention.jsonl"), indent=2))
