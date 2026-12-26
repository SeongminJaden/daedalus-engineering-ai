"""Screen projected bilateral contact for a finite set of rigid workpiece poses."""
import json

import numpy as np

from scripts import app_gripper_aperture as aperture
from scripts.choose_app_gripper_opening import MIN_CLEARANCE_MM, opened

WIDTHS_MM = (37.5, 38., 38.5)
CENTERS_MM = (-.2, 0., .2)
TRAVEL_MM = 2.
CONTACT_BAND_MM = .1
FIXED_STROKE_MM = .5


def distances(sections, width_mm, center_mm):
    if not np.isfinite([width_mm, center_mm]).all() or width_mm <= 0:
        raise ValueError("Expected finite positive width and finite center")
    left_edge, right_edge = center_mm - width_mm / 2, center_mm + width_mm / 2
    left, right = [], []
    for row in sections:
        spans = row["intervals_x_m"]
        if any(lo <= 0 <= hi for lo, hi in spans):
            raise ValueError("Crossed jaw midplane")
        a = [hi * 1000 for lo, hi in spans if hi < 0]
        b = [lo * 1000 for lo, hi in spans if lo > 0]
        if not a or not b:
            raise ValueError("Missing jaw section")
        left.append(left_edge - max(a))
        right.append(min(b) - right_edge)
    if not left:
        raise ValueError("Missing sections")
    return min(left), min(right)


def assess(gaps, strokes):
    residual = [gap - stroke for gap, stroke in zip(gaps, strokes, strict=True)]
    feasible = all(0 <= stroke <= TRAVEL_MM for stroke in strokes)
    bilateral = feasible and all(abs(gap) <= CONTACT_BAND_MM for gap in residual)
    return dict(strokes_mm=list(strokes), minimum_signed_gaps_mm=residual,
                travel_within_bound=feasible, bilateral_projection_pass=bilateral)


def audit():
    source = aperture.fixture()
    initial = opened(source, .5)
    sections = aperture.apertures(initial)
    cases = []
    for width in WIDTHS_MM:
        for center in CENTERS_MM:
            gaps = distances(sections, width, center)
            adaptive = [min(TRAVEL_MM, max(0., gap)) for gap in gaps]
            cases.append(dict(width_mm=width, center_mm=center, initial_gaps_mm=list(gaps),
                              insertion_margin_pass=min(gaps) >= MIN_CLEARANCE_MM,
                              fixed=assess(gaps, [FIXED_STROKE_MM]*2),
                              independent=assess(gaps, adaptive)))
    return dict(schema="daedalus.app_gripper_closing_screen.v1",
                source_sha256=aperture.digest(source), initial_sha256=aperture.digest(initial),
                travel_bound_mm=TRAVEL_MM, contact_band_mm=CONTACT_BAND_MM,
                insertion_margin_mm=MIN_CLEARANCE_MM, cases=cases,
                scope="Rigid projected jaw sections and illustrative centered or offset workpieces. "
                      "Independent strokes are an idealized calculation. No contact forces, "
                      "actuator feasibility, grasp stability or APP results are established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
