import json

import pytest

from scripts.workcell_binding_audit import ROOT, load, study


def test_decoded_controls_distinguish_binding_and_position():
    result = study()
    assert result == json.loads((ROOT / "workcell-binding-audit-v1.json").read_bytes())
    base, expanded = result["identity"], result["expanded"]
    assert base["bindings_and_bounds_match"] and base["referenced_meshes"] == 14
    assert expanded["referenced_meshes"] == 147 and len(expanded["split_groups"]) == 11
    assert not expanded["center_shift_um"] and not expanded["extent_change_um"]
    assert expanded["probe_gap_um"] == pytest.approx(base["probe_gap_um"], abs=.001)
    shifted, missing = result["shift_x_100um"], result["removed_node"]
    assert shifted["center_shift_um"] == {result["probe_node"]: pytest.approx(100)}
    assert not shifted["split_groups"] and shifted["probe_gap_um"] < 0 < base["probe_gap_um"]
    assert missing["probe_gap_um"] is None and missing["missing_names"] == [result["probe_node"]]


def test_rebinding_to_different_existing_mesh_is_detected():
    scene = load((ROOT / "workcell-reuse-001.glb").read_bytes())
    node = "bushing-0-1"
    pose, _ = scene.graph[node]
    scene.graph.update(frame_to=node, matrix=pose, geometry=scene.graph["roller-00"][1])
    row = study(scene.export(file_type="glb", include_normals=False))["candidate"]
    assert ["bushing-0-0", "roller-00"] in row["merged_sources"]
    assert node in row["extent_change_um"]
    assert not row["bindings_and_bounds_match"]
