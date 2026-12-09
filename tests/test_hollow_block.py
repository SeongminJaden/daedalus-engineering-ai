"""Check that cavity mass-property evidence responds to orientation and closure."""
import io

import numpy as np
import pytest
import trimesh

from scripts.prepare_hollow_block import build, measure


def test_open_block_has_no_mass_property_result():
    mesh = trimesh.load_mesh(io.BytesIO(build(True)), file_type="glb", process=False)
    mesh.update_faces(np.arange(len(mesh.faces) - 1))
    with pytest.raises(ValueError, match="closed"):
        measure(mesh.export(file_type="glb"))


def test_inverting_inner_shell_changes_signed_integral():
    mesh = trimesh.load_mesh(io.BytesIO(build(True)), file_type="glb", process=False)
    # Only the cavity has vertices strictly inside the exterior on all axes.
    inner = np.all(np.abs(mesh.vertices) < [.039, .029, .019], axis=1)
    cavity_faces = inner[mesh.faces].all(axis=1)
    assert cavity_faces.sum() == 12
    mesh.faces[cavity_faces] = mesh.faces[cavity_faces, ::-1]
    observed = measure(mesh.export(file_type="glb"))
    assert observed["signed_volume_cm3"] == pytest.approx(192 + 24, rel=1e-6)
    assert observed["centroid_mm"][0] == pytest.approx(24 * 12 / 216, rel=1e-6)
