import pytest

from scripts.compare_complex_camera_pair import compare, source_bytes, NODES, GRID
from scripts.prepare_animated_slide import parse, encode


def test_identity_and_shifted_target():
    name = "complex-workcell-001.glb"
    source = source_bytes(name)
    identity = compare(name, source, NODES[:1])
    assert all(not any("_to_" in k and k.split("_to_")[0] != k.split("_to_")[1]
                       for k in row["transitions"])
               for row in identity["rows"])
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == NODES[0]]
    assert "translation" not in node and "matrix" not in node
    node["translation"] = [.003, 0., 0.]
    shifted = compare(name, encode(doc, binary), NODES[:1])
    assert any(r["transitions"].get("visible_to_target_miss", 0)
               or r["transitions"].get("occluded_to_target_miss", 0)
               for r in shifted["rows"])
    assert all(sum(r["transitions"].values()) == GRID**2 for r in shifted["rows"])


def test_reject_unregistered_targets():
    with pytest.raises(ValueError, match="bounded subset"):
        compare("complex-workcell-001.glb", b"", ["unknown"])
