import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_ring_proxy import ROOT, study, vertex_bound_um


def test_placement_bound_and_face_correspondence():
    mesh = trimesh.creation.box()
    shifted = mesh.copy().apply_translation([3e-6, 0, 4e-6])
    assert vertex_bound_um(mesh, shifted) == pytest.approx(5)
    shifted.invert()
    with pytest.raises(ValueError):
        vertex_bound_um(mesh, shifted)
    with pytest.raises(ValueError):
        study(ROOT / "complex-workcell-001.glb")


def test_margin_bound_and_decision_counts():
    d = json.loads((ROOT / "workcell-ring-proxy-v1.json").read_bytes())
    grid = json.loads((ROOT / "workcell-ring-grid-v1.json").read_bytes())
    assert d["offsets_xz_um"] == grid["offsets_xz_um"]
    assert len(d["placements"]) == 36
    for key, r in d["placements"].items():
        source = np.array(grid["placements"][key]["margins_um"])[:, 1]
        maximum = max(abs(source-r["margins_um"]))
        assert maximum == r["max_margin_error_um"]
        assert maximum <= r["vertex_bound_um"] + 1e-6
    choices = d["screen"]["candidates"]
    assert [r["failing_pairs"] for r in choices] == [0, 0, 0, 11]
    assert sum(r["changed_vs_visual"] for r in choices) == 426
    assert all(r["inside_error_band"] == r["changed_vs_source"] == 0 for r in choices)
