"""Find symmetric closing intervals before and after ideal workpiece alignment."""
import json
import math

from scripts import app_gripper_aperture as aperture
from scripts import screen_app_gripper_closing as closing
from scripts.choose_app_gripper_opening import MIN_CLEARANCE_MM, opened


def symmetric_interval(gaps):
    if len(gaps) != 2 or not all(math.isfinite(gap) for gap in gaps):
        raise ValueError("Expected two jaw gaps")
    lo = max(0., max(gaps) - closing.CONTACT_BAND_MM)
    hi = min(closing.TRAVEL_MM, min(gaps) + closing.CONTACT_BAND_MM)
    if lo > hi:
        return dict(interval_mm=None, stroke_mm=None, passes=False)
    stroke = (lo + hi) / 2
    return dict(interval_mm=[lo, hi], stroke_mm=stroke,
                passes=closing.assess(gaps, [stroke, stroke])["bilateral_projection_pass"])


def audit():
    initial = opened(aperture.fixture(), .5)
    sections = aperture.apertures(initial)
    cases = []
    for width in closing.WIDTHS_MM:
        for center in closing.CENTERS_MM:
            before = closing.distances(sections, width, center)
            # Translate the gripper by the known center offset before insertion.
            after = closing.distances(sections, width, 0.)
            cases.append(dict(width_mm=width, center_mm=center, gripper_translation_mm=center,
                              initial_gaps_mm=list(before), aligned_gaps_mm=list(after),
                              initial_margin_pass=min(before) >= MIN_CLEARANCE_MM,
                              aligned_margin_pass=min(after) >= MIN_CLEARANCE_MM,
                              unaligned=symmetric_interval(before), aligned=symmetric_interval(after)))
    return dict(schema="daedalus.app_gripper_recentering.v1", initial_sha256=aperture.digest(initial),
                contact_band_mm=closing.CONTACT_BAND_MM, travel_bound_mm=closing.TRAVEL_MM,
                insertion_margin_mm=MIN_CLEARANCE_MM, cases=cases,
                scope="Ideal translation using known workpiece center and rigid sampled jaw surfaces. "
                      "The interval permits the stated signed projection band. No sensing, "
                      "collision-free approach, force control, grasp stability or APP result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
