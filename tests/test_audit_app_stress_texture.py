import io

import pytest
import trimesh

from scripts.audit_app_stress_texture import compare, reference


def test_texture_source_and_flipped_control():
    name = "surface-128-512.glb"
    source = reference(name)
    same = compare(name, source, 0)
    assert same["max_rgb_error"] == 0
    assert same["max_uv_error"] == 0
    mesh = trimesh.load_mesh(io.BytesIO(source), file_type="glb", process=False)
    mesh.visual.uv[:, 0] = 1 - mesh.visual.uv[:, 0]
    flipped = compare(name, mesh.export(file_type="glb"), 2)
    assert flipped["probes_above_rgb_tolerance"] > 0
    assert flipped["max_uv_error"] > .5


def test_invalid_reference_and_tolerance():
    with pytest.raises(ValueError, match="Unknown"):
        reference("../other.glb")
    with pytest.raises(ValueError, match="tolerance"):
        compare("surface-128-512.glb", b"", float("nan"))
