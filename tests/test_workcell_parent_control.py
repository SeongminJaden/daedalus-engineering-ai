import pytest

from scripts.check_workcell_parent import CONTROL, DIGEST, check, inspect_document, manifest, translation


@pytest.fixture
def doc():
    return manifest(CONTROL.read_bytes())


def test_source_control():
    result = check(CONTROL)
    assert result["candidate_sha256"] == DIGEST
    assert result["active_mesh_nodes"] == 36
    assert result["mesh_references"] == 1
    assert not result["detached_names"]
    assert result["max_world_origin_error_um"] == 0
    assert not result["flattened_with_origins_preserved"]


def test_flatten_and_drift(doc):
    parent = doc["nodes"][0]
    doc["scenes"][0]["nodes"] = parent.pop("children")
    for node in doc["nodes"][1:]:
        node["translation"] = [x+y for x, y in zip(translation(parent), translation(node))]
        node.pop("matrix", None)
    result = inspect_document(doc)
    assert len(result["detached_names"]) == 36
    assert result["flattened_with_origins_preserved"]
    doc["nodes"][1]["translation"][0] += 2e-5
    result = inspect_document(doc)
    assert not result["flattened_with_origins_preserved"]
    assert result["max_world_origin_error_um"] == pytest.approx(20)


@pytest.mark.parametrize("name", ["renamed", ""])
def test_parent_name_change(doc, name):
    doc["nodes"][0]["name"] = name
    result = inspect_document(doc)
    assert len(result["detached_names"]) == 36
    assert not result["flattened_with_origins_preserved"]


def test_inactive_and_renamed(doc):
    doc["nodes"][0]["children"].remove(1)
    doc["nodes"][2]["name"] = "other"
    result = inspect_document(doc)
    assert result["missing_names"] == sorted(["bushing-0-0", manifest(CONTROL.read_bytes())["nodes"][2]["name"]])
    assert result["unexpected_names"] == ["other"]
    assert result["active_mesh_nodes"] == 35


def test_invalid_controls(doc):
    doc["nodes"][1]["scale"] = [2, 1, 1]
    with pytest.raises(ValueError, match="translations"):
        inspect_document(doc)
    doc["nodes"][1].pop("scale")
    doc["nodes"][0]["children"].append(1)
    with pytest.raises(ValueError, match="Repeated"):
        inspect_document(doc)
