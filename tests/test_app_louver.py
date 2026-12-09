import io
from pathlib import Path
import zipfile

import numpy as np
import pytest
import trimesh

from scripts.evaluate_app_louver import section


@pytest.mark.parametrize("count", [4, 8, 16])
def test_missing_third_blade(count):
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-workcell-001.zip"
    with zipfile.ZipFile(path) as archive:
        blob = archive.read(f"louver-{count}.glb")
    reference = section(blob, 0.)
    assert reference["blade_count"] == count
    # The archived GLB stores binary32 positions.
    np.testing.assert_allclose(reference["widths_m"], .001, rtol=0, atol=2e-8)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
    scene.delete_geometry("louver-0002")
    observed = section(scene.export(file_type="glb"), 0.)
    expected = reference["projected_intervals_m"]
    assert observed["projected_intervals_m"] == expected[:2] + expected[3:]
    assert section(blob, .21)["blade_count"] == 0
