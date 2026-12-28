"""Minimum axial correction of up to two left teeth at fixed pad pitch."""
import hashlib
from itertools import combinations
import json

import numpy as np

from scripts import gripper_pad_alignment as pads


def corrections(left, right):
    if pads.fit(left, right)["status"] == "unresolved_correspondence":
        raise ValueError("Expected six pairs")
    half = pads.PAD_MM / 2 + pads.ERROR_MM
    lo, hi = left[:, 0] + half - pads.CENTERS, left[:, 1] - half - pads.CENTERS
    lower = max(right[:, 0] + half - pads.CENTERS)
    upper = min(right[:, 1] - half - pads.CENTERS)
    best = None
    results = []
    for count in range(3):
        for indices in combinations(range(len(left)), count):
            fixed = np.ones(len(left), dtype=bool)
            fixed[list(indices)] = False
            a, b = max(lower, max(lo[fixed])), min(upper, min(hi[fixed]))
            if a > b or np.any(lo > hi):
                continue
            # The largest distance to any free window is minimized at the
            # midpoint of its extreme bounds, projected onto the fixed window.
            mid = (max(lo[~fixed]) + min(hi[~fixed])) / 2 if count else 0.
            shift = np.clip(mid, a, b)
            delta = shift - np.clip(shift, lo, hi)
            corrected = left + delta[:, None]
            if np.any(corrected[:-1, 1] >= corrected[1:, 0]):
                raise ValueError("Unresolved tooth spacing after correction")
            centers = pads.CENTERS + shift
            for side in (corrected, right):
                if np.any(centers - half < side[:, 0] - 1e-10) or np.any(centers + half > side[:, 1] + 1e-10):
                    raise ValueError("Corrected support misses a pad")
            peak = float(max(abs(delta)))
            if best is None or peak < best["peak_mm"]:
                best = dict(peak_mm=peak, shift_mm=float(shift), left_delta_mm=delta.tolist())
        results.append(dict(max_moving=count, solution=best))
    return results


def report():
    return dict(schema="daedalus.gripper_pad_relief.v1", pad_mm=pads.PAD_MM, error_mm=pads.ERROR_MM,
                centers_mm=pads.CENTERS.tolist(), scope="Synthetic axial sections only. Right jaw fixed.",
                cases={name: dict(sha256=hashlib.sha256(blob).hexdigest(),
                                  budgets=corrections(*pads.teeth.jaw_sections(blob)))
                       for name, blob in pads.controls().items()})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
