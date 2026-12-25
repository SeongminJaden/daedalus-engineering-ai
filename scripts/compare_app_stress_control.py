"""Compare a pinned APP stress case's height and texture against one local return."""
import hashlib
import math

from scripts.audit_app_stress_texture import reference, surface
from scripts.audit_app_texture_minification import compare_images
from scripts.evaluate_app_surface import evaluate

CASES = ("surface-128-512.glb", "surface-768-512.glb", "surface-768-4096.glb")


def compare(output, tolerance, name, height_tolerance_mm=.1):
    if name not in CASES:
        raise ValueError("Unknown stress source")
    if not math.isfinite(height_tolerance_mm) or height_tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative height tolerance")
    source = reference(name)
    _, _, expected = surface(source)
    _, _, supplied = surface(output)
    texture = compare_images(expected, supplied, tolerance=tolerance)
    geometry = evaluate(output, reference_blob=source)
    comparison = geometry["source_comparison"]
    error = comparison["max_abs_mm"]
    status = ("review_incomplete" if comparison["paired"] != geometry["probes"] or error is None
              else "within_screen" if error <= height_tolerance_mm else "outside_screen")
    return dict(schema="daedalus.app_stress_control.v1", source_sha256=hashlib.sha256(source).hexdigest(),
                supplied_sha256=hashlib.sha256(output).hexdigest(), texture=texture, geometry=geometry,
                geometry_screen=dict(status=status, tolerance_mm=height_tolerance_mm, max_abs_mm=error),
                scope="Height probes and encoded texture area means. UV registration and rendered "
                      "performance require separate checks.")
