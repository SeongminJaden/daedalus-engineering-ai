import json
from io import BytesIO

import numpy as np
import pytest
import trimesh

from scripts.workcell_probe_transfer import ROOT, bushings, compare_sources, study


def test_local_translation_and_world_frame_are_separate():
    mesh = trimesh.creation.box()
    shifted = mesh.copy().apply_translation([.13, 0, .07])
    result = compare_sources(mesh, shifted, shifted.copy())
    assert result["max_vertex_residual_um"] < .001
    with pytest.raises(ValueError, match="placement"):
        compare_sources(mesh, shifted, mesh)
    shifted.vertices[0, 1] += .000001
    with pytest.raises(ValueError, match="geometry"):
        compare_sources(mesh, shifted, shifted.copy())
    with pytest.raises(ValueError, match="archived"):
        study(ROOT / "complex-workcell-001.glb", ROOT / "isolated-bushing-415-source.glb")


def test_exact_placement_extraction():
    part = bushings(ROOT / "complex-workcell-001.glb")["bushing-2-5"]
    glb = trimesh.Scene(part).export(file_type="glb")
    copy = trimesh.load_scene(BytesIO(glb), file_type="glb", process=False).to_mesh()
    np.testing.assert_array_equal(part.vertices, copy.vertices)
    np.testing.assert_array_equal(part.faces, copy.faces)


def test_archived_probe_counts():
    d = json.loads((ROOT / "workcell-probe-transfer-v1.json").read_bytes())
    assert d["site"] == 15 and d["source415_max_deg"] == 0
    assert 0 < d["alignment"]["max_vertex_residual_um"] < .1
    for name, count in (("reference400", 1800), ("placement400", 857), ("isolated415", 0)):
        row = d["results"][name]
        assert sum(row["above_by_offset"]) == sum(row["above_by_span"]) == count
