import io

import pytest
import trimesh

from scripts.audit_app_stress_texture import reference
from scripts.bind_app_control_completion import stress_contradicted
from scripts.compare_app_stress_control import compare


def test_height_shift_cannot_pass_on_unchanged_texture():
    source = reference("surface-128-512.glb")
    identity = compare(source, 2, "surface-128-512.glb")
    assert identity["geometry_screen"]["status"] == "within_screen"
    assert not stress_contradicted(identity)
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    next(iter(scene.geometry.values())).apply_translation([0, 0, .002])
    shifted = compare(scene.export(file_type="glb"), 2, "surface-128-512.glb")
    assert shifted["texture"]["pixels_above_tolerance"] == 0
    assert shifted["geometry_screen"]["max_abs_mm"] == pytest.approx(2., abs=.001)
    assert shifted["geometry_screen"]["status"] == "outside_screen"
    assert stress_contradicted(shifted)


def test_height_tolerance_must_be_finite():
    with pytest.raises(ValueError):
        compare(b"", 2, "surface-128-512.glb", float("nan"))


def test_uv_flip_preserves_image_but_fails_registered_screen():
    from scripts.audit_app_spatial_texture import compare as spatial
    from scripts.bind_app_control_completion import registration_contradicted

    source = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    mesh.visual.uv[:, 0] = 1 - mesh.visual.uv[:, 0]
    candidate = scene.export(file_type="glb")
    image = compare(candidate, 2, "surface-128-512.glb")
    assert image["texture"]["pixels_above_tolerance"] == 0
    registration = spatial("surface-128-512.glb", candidate, 2)
    assert registration["max_image_delta"] == 0
    assert registration["probes_above_rgb_tolerance"] == 289
    assert registration_contradicted(registration)


def test_stress_completion_requires_registered_evidence():
    from scripts.bind_app_control_completion import completion
    from scripts.build_app_return_evidence import packet
    from scripts.audit_app_stress_texture import digest

    source = reference("surface-128-512.glb")
    evidence = packet("stress-base", source, 2)
    record = dict(manual_receipt_verified=True, billing_final_verified=True,
                  control_pass_verified=True, verification_reference="synthetic",
                  input_sha256=digest(source), packet=evidence, receipt={})
    with pytest.raises(ValueError, match="texture registration"):
        completion(record)
