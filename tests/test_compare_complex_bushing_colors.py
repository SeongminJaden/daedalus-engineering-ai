import numpy as np
import pytest

from scripts import compare_complex_bushing_colors as screen
from scripts.prepare_animated_slide import parse, encode


def test_reordered_and_corrupt_vertex_colors():
    pos = np.array([[0., 0., 0.], [.01, 0., 0.], [0., .01, 0.]])
    rgba = np.array([[1., 0., 0., 1.], [0., 1., 0., 1.], [0., 0., 1., 1.]])
    assert screen.compare_node((pos, rgba), (pos[::-1], rgba[::-1]))["changed_points"] == 0
    changed = rgba.copy()
    changed[1, 1] = 0
    assert screen.compare_node((pos, rgba), (pos, changed))["changed_points"] == 1
    missing = screen.compare_node((pos, rgba), (pos[:2], None))
    assert missing["unmatched_source"] == 1 and missing["changed_points"] is None


def test_conflicting_duplicate_color_is_unassessed():
    pos = np.array([[0., 0., 0.], [0., 0., 0.]])
    colors = np.array([[1., 0., 0., 1.], [0., 1., 0., 1.]])
    row = screen.compare_node((pos, colors), (pos[:1], colors[:1]))
    assert row["ambiguous_points"] == 1 and row["compared_points"] == 0


def test_real_source_identity_and_transformed_scene_rejected():
    name = next(iter(screen.PINS))
    raw = screen.source_bytes(name)
    ref = screen.colors(raw)
    assert len(ref) == 36
    target = ref["bushing-0-0"]
    assert screen.compare_node(target, target)["changed_points"] == 0
    doc, binary = parse(raw)
    doc["nodes"][0]["translation"] = [1, 0, 0]
    with pytest.raises(ValueError, match="flat"):
        screen.colors(encode(doc, binary))


def test_glb_color_accessor_mutation_is_detected():
    raw = screen.source_bytes(next(iter(screen.PINS)))
    doc, binary = parse(raw)
    node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    accessor = doc["accessors"][prim["attributes"]["COLOR_0"]]
    assert accessor["componentType"] == 5121 and accessor["type"] == "VEC4"
    view = doc["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    changed = bytearray(binary)
    for offset in range(start, start + 4 * accessor["count"], 4):
        changed[offset] = 255 - changed[offset]
    before = screen.colors(raw)["bushing-0-0"]
    after = screen.colors(encode(doc, bytes(changed)))["bushing-0-0"]
    assert screen.compare_node(before, after)["changed_points"] > 0
