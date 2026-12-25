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


STRESS_SOURCES = {
    "stress-base": "surface-128-512.glb",
    "stress-mesh": "surface-768-512.glb",
    "stress-texture": "surface-128-4096.glb",
    "stress-combined": "surface-768-4096.glb",
}


def packet(case, blob, tolerance, texture_registration=False, surface_topology=False, resource_profile=False, texture_pyramid=False, texture_attribution=False, landmarks=None, landmark_influence=False):
    if case not in CASES:
        raise ValueError("Unknown APP case")
    compare, unit = CASES[case]
    if unit == "encoded_rgb_levels":
        if type(tolerance) is not int or not 0 <= tolerance <= 255:
            raise ValueError("Color tolerance must be an integer RGB level in 0–255")
    if (texture_registration or texture_attribution) and case not in STRESS_SOURCES:
        raise ValueError("Texture registration requires a stress case")
    if surface_topology and case not in STRESS_SOURCES:
        raise ValueError("Surface topology requires a stress case")
    if resource_profile and case not in STRESS_SOURCES:
        raise ValueError("Resource profile requires a stress case")
    if texture_pyramid and case not in STRESS_SOURCES:
        raise ValueError("Texture pyramid requires a stress case")
    if landmark_influence and landmarks is None:
        raise ValueError("Landmark influence requires asset-bound landmarks")
    result = compare(blob, tolerance)
    report = dict(schema="daedalus.app_return_evidence.v1", case_id=case,
                tolerance_unit=unit, tolerance=tolerance,
                supplied_sha256=hashlib.sha256(blob).hexdigest(), supplied_bytes=len(blob),
                measurement=result, service_provenance=None, elapsed_seconds=None, credit_debit=None,
                scope="Local file measurements only. Host approval, build, preset and service receipt remain unverified.")
    if landmarks is not None:
        from scripts.compare_app_landmark_registration import bind
        report["landmark_registration"] = bind(landmarks, result["source_sha256"], report["supplied_sha256"])
        if landmark_influence:
            from scripts.audit_app_landmark_influence import audit
            report["landmark_influence"] = audit(landmarks)
            if report["landmark_influence"]["input_sha256"] != report["landmark_registration"]["input_sha256"]:
                raise ValueError("Landmark influence input mismatch")
    if texture_registration or texture_attribution:
        from scripts.audit_app_spatial_texture import compare as compare_registration
        registration = compare_registration(STRESS_SOURCES[case], blob, tolerance)
        if (registration["source_sha256"] != result["source_sha256"]
                or registration["supplied_sha256"] != report["supplied_sha256"]):
            raise ValueError("Texture registration does not match packet assets")
        report["texture_registration"] = registration
    if surface_topology:
        from scripts.audit_app_surface_topology import compare as compare_topology
        from scripts.audit_app_boundary_registration import compare as compare_boundary
        report["surface_topology"] = compare_topology(STRESS_SOURCES[case], blob)
        report["boundary_registration"] = compare_boundary(STRESS_SOURCES[case], blob)
    if resource_profile:
        from scripts.audit_app_return_resources import compare as compare_resources
        report["resource_profile"] = compare_resources(STRESS_SOURCES[case], blob)
    if texture_pyramid:
        from scripts.audit_app_texture_pyramid import compare as compare_pyramid
        report["texture_pyramid"] = compare_pyramid(case, blob)
    if texture_attribution:
        from scripts.analyze_app_texture_attribution import analyze
        report["texture_attribution"] = analyze(report["texture_registration"])
    return report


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
    p.add_argument("--texture-registration", action="store_true",
                   help="Add a spatial UV and RGB screen for stress cases")
    p.add_argument("--surface-topology", action="store_true",
                   help="Add welded topology and spatial boundary screens for stress cases")
    p.add_argument("--resource-profile", action="store_true", help="Add local resource proxies for stress cases")
    p.add_argument("--texture-pyramid", action="store_true", help="Include multi-scale image contrast evidence")
    p.add_argument("--texture-attribution", action="store_true", help="Include spatial image and UV attribution")
    p.add_argument("--landmarks", type=Path, help="Explicit asset-bound metric landmark pairs")
    p.add_argument("--landmark-influence", action="store_true", help="Screen omission sensitivity of bound landmarks")
    args = p.parse_args()
    try:
        tol = cli_tolerance(args.case, args.tolerance)
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(packet(args.case, args.candidate.read_bytes(), tol, args.texture_registration,
                            args.surface_topology, args.resource_profile, args.texture_pyramid, args.texture_attribution,
                            args.landmarks.read_bytes() if args.landmarks else None, args.landmark_influence), indent=2, allow_nan=False))
