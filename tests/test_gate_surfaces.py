import numpy as np
import trimesh

from scripts import review_gate_surfaces as surface


def test_point_to_triangle_distance_has_metric_units():
    mesh = trimesh.Trimesh(vertices=[[0,0,0],[1,0,0],[0,1,0]], faces=[[0,1,2]], process=False)
    shifted = mesh.copy()
    shifted.apply_translation([0,0,.001])
    distance, probes = surface.distance(mesh, shifted)
    assert probes == 7
    assert np.isclose(distance, 1)


def test_dent_preserves_bounds_but_changes_surface():
    from scripts import review_workcell_gate_return as gate
    a, b = surface.meshes(gate.source_blob()), surface.meshes(surface.dented_control())
    np.testing.assert_allclose(a["transfer-gate"].bounds, b["transfer-gate"].bounds, atol=1e-8)
    r = surface.measure(surface.dented_control())
    assert r["changed_nodes"] == ["transfer-gate"]
    assert r["nodes"]["transfer-gate"]["source_to_output_mm"] > 3.9
