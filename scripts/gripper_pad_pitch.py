"""Bound rigid pad length with one shared pitch and axial displacement."""
import json

import numpy as np
from scipy.optimize import linprog

from scripts import gripper_pad_alignment as pads


def optimize(left, right, pitch_adjustment_mm):
    if pitch_adjustment_mm < 0 or not np.isfinite(pitch_adjustment_mm):
        raise ValueError("Invalid pitch adjustment")
    if pads.fit(left, right)["status"] == "unresolved_correspondence":
        return dict(status="unresolved_correspondence")
    lo = np.maximum(left[:, 0], right[:, 0]) + pads.ERROR_MM - pads.CENTERS
    hi = np.minimum(left[:, 1], right[:, 1]) - pads.ERROR_MM - pads.CENTERS
    # Axial displacement at the middle of the array, pitch change, half length.
    i = np.arange(len(lo)) - (len(lo) - 1)/2
    basis = np.column_stack((np.ones_like(i), i))
    lhs = np.column_stack((np.vstack((-basis, basis)), np.ones(2*len(i))))
    result = linprog([0, 0, -1], A_ub=lhs, b_ub=np.r_[-lo, hi],
                     bounds=[(None, None), (-pitch_adjustment_mm, pitch_adjustment_mm), (0, None)])
    if result.status == 2:
        return dict(status="no_common_center")
    if not result.success:
        raise ValueError("Pitch optimization unresolved")
    shift, change, half = result.x
    center = shift + change*i
    if np.min(np.r_[center-half-lo, hi-center-half]) < -1e-7:
        raise ValueError("Invalid reconstructed placement")
    return dict(status="solved", max_length_mm=float(2*half), pitch_mm=float(20+change),
                midpoint_shift_mm=float(shift), fits_4mm=bool(2*half >= pads.PAD_MM))


def report():
    rows = {}
    for name, blob in pads.controls().items():
        jaws = pads.teeth.jaw_sections(blob)
        rows[name] = dict(sha256=pads.teeth.baseline.aperture.digest(blob),
                          fixed=optimize(*jaws, 0), adjustable=optimize(*jaws, 1))
    return dict(schema="daedalus.gripper_pad_pitch.v1", placement_error_mm=pads.ERROR_MM,
                pitch_bounds_mm=[19, 21], cases=rows,
                scope="Synthetic tooth sections, equal pad lengths and uniform pitch. "
                      "Static axial support only. No force or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
