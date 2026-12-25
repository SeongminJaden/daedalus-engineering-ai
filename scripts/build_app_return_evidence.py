"""Build a local evidence packet for one supplied APP return."""
import argparse
import hashlib
from functools import partial
import json
from pathlib import Path

from scripts import compare_app_bin_aisles as bins
from scripts import compare_app_cable_sections as cable
from scripts import compare_app_color_target as color
from scripts import compare_app_conveyor_sections as conveyor
from scripts import compare_app_inspection_contrast as inspection
from scripts import compare_app_louver_sections as louver
from scripts import audit_app_texture_minification as minification
from scripts.compare_app_stress_control import compare as stress

CASES = {
    "bin": (bins.compare, "section_bounds_mm"),
    "cable": (cable.compare, "section_bounds_mm"),
    "color": (color.compare, "encoded_rgb_levels"),
    "conveyor": (conveyor.compare, "section_bounds_mm"),
    "smoke": (partial(conveyor.compare, source_name="conveyor-4.glb"), "section_bounds_mm"),
    "roller": (partial(conveyor.compare, source_name="conveyor-16.glb"), "section_bounds_mm"),
    "inspection": (inspection.compare, "encoded_contrast_levels"),
    "louver": (louver.compare, "section_bounds_mm"),
    "stress-base": (partial(stress, name="surface-128-512.glb"), "encoded_rgb_levels"),
    "stress-mesh": (partial(stress, name="surface-768-512.glb"), "encoded_rgb_levels"),
    "stress-texture": (minification.compare, "encoded_rgb_levels"),
    "stress-combined": (partial(stress, name="surface-768-4096.glb"), "encoded_rgb_levels"),
}


def packet(case, blob, tolerance):
    if case not in CASES:
        raise ValueError("Unknown APP case")
    compare, unit = CASES[case]
    if unit == "encoded_rgb_levels":
        if type(tolerance) is not int or not 0 <= tolerance <= 255:
            raise ValueError("Color tolerance must be an integer RGB level in 0–255")
    result = compare(blob, tolerance)
    return dict(schema="daedalus.app_return_evidence.v1", case_id=case,
                tolerance_unit=unit, tolerance=tolerance,
                supplied_sha256=hashlib.sha256(blob).hexdigest(), supplied_bytes=len(blob),
                measurement=result, service_provenance=None, elapsed_seconds=None, credit_debit=None,
                scope="Local file measurements only. Host approval, build, preset and service receipt remain unverified.")


def cli_tolerance(case, value):
    if CASES[case][1] == "encoded_rgb_levels":
        if not value.is_integer():
            raise ValueError("Color tolerance must be an integer RGB level")
        return int(value)
    return value


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", choices=CASES)
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance", required=True, type=float)
    args = p.parse_args()
    try:
        tol = cli_tolerance(args.case, args.tolerance)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(packet(args.case, args.candidate.read_bytes(), tol), indent=2, allow_nan=False))
