import numpy as np
import pytest
from scripts import prepare_beta_normal_hierarchy as study
from scripts.prepare_animated_slide import parse
from scripts.prepare_web_textured_bank import accessor


def test_vertex_normal_validation():
    v = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    f = np.array([[0, 1, 2]])
    assert np.allclose(study.vertex_normals(v, f), [[0., 0., 1.]]*3)
    with pytest.raises(ValueError):
        study.vertex_normals(v, np.array([[0, 0, 1]]))


def test_generated_app_hierarchy_has_explicit_unit_normals():
    blob, manifest = study.build("app")
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == manifest["target"]]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    normals = accessor(doc, data, primitive["attributes"]["NORMAL"], 5126, "VEC3", 3, "<f4")
    assert np.allclose(np.linalg.norm(normals, axis=1), 1)
    assert study.sha(blob) == manifest["glb_sha256"]
    assert manifest["max_world_transform_error_m"] < 1e-9
    assert not manifest["submission_authorized"]
    with pytest.raises(ValueError):
        study.build("unknown")


def test_generated_web_hierarchy_has_scaled_parent_and_unit_normals():
    blob, manifest = study.build("web")
    doc, data = parse(blob)
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == manifest["target"]]
    parent, = [n for n in doc["nodes"] if index in n.get("children", [])]
    assert parent["scale"] == study.hierarchy.SCALE.tolist()
    primitive, = doc["meshes"][doc["nodes"][index]["mesh"]]["primitives"]
    normal = accessor(doc, data, primitive["attributes"]["NORMAL"], 5126, "VEC3", 3, "<f4")
    assert np.allclose(np.linalg.norm(normal, axis=1), 1)
    assert manifest["max_world_transform_error_m"] < 1e-9
