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
