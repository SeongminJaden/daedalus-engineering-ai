"""Screen a rigid workpiece yaw against the selected synthetic gripper sections."""
import json
import math

from scripts import app_gripper_aperture as aperture
from scripts import export_app_gripper_refinement as export
from scripts.choose_app_gripper_opening import MIN_CLEARANCE_MM
from scripts.screen_app_gripper_closing import distances

PIVOT_Y_M = .075
WIDTH_MM = 38.5


def screen(sections, yaw_deg):
    if not math.isfinite(yaw_deg) or abs(yaw_deg) > 5 or not sections:
        raise ValueError("Expected sections and a finite yaw within 5 degrees")
    theta = math.radians(yaw_deg)
    half_width = WIDTH_MM / (2 * math.cos(theta))
    rows = []
    for section in sections:
        spans = section["intervals_x_m"]
        if any(lo <= 0 <= hi for lo, hi in spans):
            raise ValueError("Crossed jaw midplane")
        left = [hi * 1000 for lo, hi in spans if hi < 0]
        right = [lo * 1000 for lo, hi in spans if lo > 0]
        if not left or not right:
            raise ValueError("Missing jaw section")
        center = math.tan(theta) * (section["y_m"] - PIVOT_Y_M) * 1000
        gaps = (center - half_width - max(left), min(right) - center - half_width)
        rows.append(dict(y_m=section["y_m"], center_mm=center, left_mm=gaps[0], right_mm=gaps[1]))
    worst = min(min(r["left_mm"], r["right_mm"]) for r in rows)
    return dict(yaw_deg=yaw_deg, minimum_gap_mm=worst, margin_pass=worst >= MIN_CLEARANCE_MM, rows=rows)


def audit():
    blob, manifest = export.candidate()
    sections = aperture.apertures(blob)
    cases = {str(yaw): screen(sections, yaw) for yaw in (0., -1., 1.)}
    centered = min(distances(sections, WIDTH_MM, 0.))
    if abs(centered - cases["0.0"]["minimum_gap_mm"]) > 1e-9:
        raise ValueError("Centered screen mismatch")
    return dict(schema="daedalus.app_gripper_yaw_control.v1", source_sha256=manifest["glb_sha256"],
                width_mm=WIDTH_MM, pivot_y_m=PIVOT_Y_M, minimum_margin_mm=MIN_CLEARANCE_MM,
                cases=cases, scope="Rigid projected infinite strip at sampled jaw planes. "
                                  "No workpiece end, insertion path, contact force or APP result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
