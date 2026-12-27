import pytest
import trimesh

from scripts import audit_app_grating_spring as study


def test_authored_helix_and_missing_turn_control():
    result = study.audit()
    assert result["input"]["positive_sections"] == result["input"]["negative_sections"] == 23
    assert result["input"]["local_pass"] and not result["submission_authorized"]
    turns, diameter, wire = study.dimensions()
    scene = trimesh.Scene()
    scene.add_geometry(study.mesh_for(turns-1, diameter, wire), node_name="grating-spring", geom_name="grating-spring")
    wrong = study.measure(scene.export(file_type="glb", include_normals=False))
    assert wrong["positive_sections"] == wrong["negative_sections"] == 22
    assert not wrong["local_pass"]
    with pytest.raises(ValueError):
        study.mesh_for(0, diameter, wire)
