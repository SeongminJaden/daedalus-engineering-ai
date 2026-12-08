"""Calibrate uniform bilinear sampling against archived pixel integrals."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np


def weights(low, high, size, count):
    if not 0 <= low < high <= size - 1:
        raise ValueError("Pixel footprint outside patch")
    positions = low + (np.arange(count) + 0.5) * (high - low) / count
    left = np.floor(positions).astype(int)
    fraction = positions - left
    # Separable interpolation avoids allocating a dense count-by-count array.
    total = np.bincount(left, 1 - fraction, minlength=size)
    total += np.bincount(left + 1, fraction, minlength=size)
    return total / count


def calibrate(path, count, tolerance):
    if count <= 0 or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Expected positive sample count and finite nonnegative tolerance")
    payload = path.read_bytes()
    errors = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        cases = json.loads(archive.read("cases.json"))
        if not cases:
            raise ValueError("Empty calibration archive")
        with np.load(io.BytesIO(archive.read("patches.npz")), allow_pickle=False) as patches:
            for case in cases:
                key = case["key"]
                if key in errors:
                    raise ValueError(f"Repeated footprint {key}")
                patch = patches[key]
                x0, x1, y0, y1 = case["bounds"]
                horizontal = weights(x0, x1, patch.shape[1], count)
                vertical = weights(y0, y1, patch.shape[0], count)
                estimate = float(vertical @ patch @ horizontal)
                error = abs(estimate - case["reference"])
                if not np.isfinite(error):
                    raise ValueError(f"Nonfinite error for {key}")
                errors[key] = error
    flagged = {key: value for key, value in errors.items() if value > tolerance}
    return dict(archive_sha256=hashlib.sha256(payload).hexdigest(),
                samples_per_axis=count, tolerance=tolerance, footprints=len(errors),
                max_absolute_error=max(errors.values()), flagged=flagged,
                status="undersampled" if flagged else "within_tolerance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--samples-per-axis", type=int, required=True)
    parser.add_argument("--tolerance", type=float, required=True,
                        help="Maximum absolute error in encoded intensity levels")
    args = parser.parse_args()
    report = calibrate(args.archive, args.samples_per_axis, args.tolerance)
    print(json.dumps(report, indent=2, allow_nan=False))
    return 1 if report["flagged"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
