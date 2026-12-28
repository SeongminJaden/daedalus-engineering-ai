"""Discrete tooth and placement settings under independent axial build errors."""
import hashlib
import json

import numpy as np

from scripts import gripper_pad_alignment as pads

GRID_MM = .1
BUILD_MM = .10
MAX_STEPS = 30


def solve(left, right):
    if pads.fit(left, right)["status"] == "unresolved_correspondence":
        raise ValueError("Expected six pairs")
    half = pads.PAD_MM / 2 + pads.ERROR_MM + BUILD_MM
    candidates = []
    for tick in range(-MAX_STEPS, MAX_STEPS + 1):
        center = pads.CENTERS + tick * GRID_MM
        if np.any(right[:, 0] > center - half) or np.any(right[:, 1] < center + half):
            continue
        # For this part setting, choose each tooth's smallest permitted move.
        lo = np.maximum(-MAX_STEPS, np.ceil((center + half - left[:, 1]) / GRID_MM))
        hi = np.minimum(MAX_STEPS, np.floor((center - half - left[:, 0]) / GRID_MM))
        if np.any(lo > hi):
            continue
        steps = np.clip(0, lo, hi).astype(int)
        count = np.count_nonzero(steps)
        if count > 2:
            continue
        for side in (left + steps[:, None] * GRID_MM, right):
            if np.any(side[:-1, 1] + 2 * BUILD_MM >= side[1:, 0]):
                raise ValueError("Spacing under build error unresolved")
        candidates.append((int(max(abs(steps))), count, abs(tick), tick, steps.tolist()))
    results = []
    for budget in range(3):
        best = min((row for row in candidates if row[1] <= budget), default=None)
        results.append(None if best is None else dict(peak_steps=best[0], part_steps=best[3], left_steps=best[4]))
    return results


def report():
    return dict(schema="daedalus.gripper_pad_grid.v1", grid_mm=GRID_MM, build_mm=BUILD_MM,
                placement_error_mm=pads.ERROR_MM, pad_mm=pads.PAD_MM, max_steps=MAX_STEPS,
                centers_mm=pads.CENTERS.tolist(), moving_budgets=[0, 1, 2],
                cases={key: dict(sha256=hashlib.sha256(blob).hexdigest(),
                                 solutions=solve(*pads.teeth.jaw_sections(blob)))
                       for key, blob in pads.controls().items()})


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
