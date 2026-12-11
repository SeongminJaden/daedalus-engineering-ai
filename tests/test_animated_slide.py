"""Read the generated GLB bytes independently of a 3D modeller."""
import io
import struct

import numpy as np
import pytest
import trimesh

from scripts.prepare_animated_slide import build, parse, record


def test_frozen_control_only_changes_animation_and_rebuild_is_stable():
    a, b = build()
    assert (a, b) == build()
    doc, data = parse(a)
    frozen, frozen_data = parse(b)
    clip, = doc.pop("animations")
    assert doc == frozen and data == frozen_data
    channel, = clip["channels"]
    assert doc["nodes"][channel["target"]["node"]]["name"] == "carriage"
    assert channel["target"]["path"] == "translation"
    sampler = clip["samplers"][channel["sampler"]]
    assert sampler["interpolation"] == "LINEAR"

    def floats(which):
        accessor = doc["accessors"][sampler[which]]
        view = doc["bufferViews"][accessor["bufferView"]]
        assert accessor["componentType"] == 5126
        return np.frombuffer(data, "<f4", view["byteLength"] // 4, view["byteOffset"])

    assert np.array_equal(floats("input"), [0., 1.])
    assert np.allclose(floats("output").reshape(2, 3), [[0, 0, 0], [.05, 0, 0]])
    mesh = trimesh.load_scene(io.BytesIO(b), file_type="glb", process=False)
    assert set(mesh.geometry) == {"carriage", "stop"}
    assert sum(len(m.faces) for m in mesh.geometry.values()) == 24
    gap = mesh.geometry["stop"].bounds[0, 0] - mesh.geometry["carriage"].bounds[1, 0]
    assert (gap - floats("output")[::3]) * 1000 == pytest.approx([40, -10], abs=1e-4)
    assert record(b)["animation_clips"] == 0


def test_truncated_or_mislabelled_chunk_is_rejected():
    a, _ = build()
    with pytest.raises(ValueError):
        parse(a[:-4])
    offset = 24 + struct.unpack_from("<I", a, 12)[0]
    with pytest.raises(ValueError):
        parse(a[:offset] + b"TEST" + a[offset + 4:])


def test_triangle_contact_rejects_overlapping_boxes_with_disjoint_faces():
    from scripts.measure_slide_contact import first_contact

    moving = np.array([[[0., 0., 0.], [0., 2., 0.], [0., 0., 2.]]])
    fixed = moving + [4., 1.5, 1.5]
    stroke = np.array([10., 0., 0.])
    assert first_contact(moving, fixed, stroke) is None
    hit = first_contact(moving, fixed - [0., 1., 1.], stroke)
    assert hit["stroke_fraction"] == pytest.approx(.4)
