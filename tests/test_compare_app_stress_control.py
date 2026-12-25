from scripts.audit_app_stress_texture import reference
from scripts.compare_app_stress_control import compare


def test_pinned_stress_control_has_zero_paired_error():
    source = reference("surface-128-512.glb")
    report = compare(source, 2, "surface-128-512.glb")
    assert report["source_sha256"] == report["supplied_sha256"]
    assert report["texture"]["mean_absolute_rgb_error"] == 0
    assert report["geometry"]["source_comparison"]["max_abs_mm"] == 0
