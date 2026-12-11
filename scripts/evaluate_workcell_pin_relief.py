"""Evaluate a calibrated patch-height statistic on the archived job 400 rasters."""
import json
from pathlib import Path

import numpy as np


def relief_mm(patches):
    """Return the lower-quartile height above the fifth percentile, per patch."""
    low, quartile = np.percentile(patches, [5, 25], axis=(-2, -1))
    return 1000 * (quartile - low)


def registration_sweep(export, truth, threshold, pitch_m, trim):
    """Translate a fixed-size crop within the stored field, at native pitch."""
    rows, cols = export.shape[-2:]
    if (rows, cols) != (32, 48):
        raise ValueError("Registration sweep requires 32 by 48 site images")
    offsets = []
    height, width = rows - 2 * trim, cols - 2 * trim
    for dz in range(-8, 9):
        for dx in range(-8, 9):
            # World Z increases opposite to the image row index.
            top, left = trim - dz, trim + dx
            patch = export[:, top:top + height, left:left + width]
            present = relief_mm(patch) > threshold
            offsets.append(dict(x_px=dx, z_px=dz,
                                false_positive=int(np.count_nonzero(present & ~truth)),
                                false_negative=int(np.count_nonzero(~present & truth))))
    return dict(patch_shape=[height, width], pitch_m=float(pitch_m), offsets=offsets)


def evaluate(archive, labels, *, registration=False):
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
        report = dict(source_min_mm=positive, removal_max_mm=negative,
                      threshold_mm=threshold, export_results=results)
        if registration:
            report["registration"] = [registration_sweep(export, truth, threshold, data["pitch_m"], trim)
                                      for trim in (8, 11, 12)]
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registration", action="store_true",
                        help="Translate three inspection windows in world X and Z")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    print(json.dumps(evaluate(root / "workcell-web-400-pin-rasters.npz",
                              root / "workcell-web-400-pin-retention.jsonl",
                              registration=args.registration), indent=2))
