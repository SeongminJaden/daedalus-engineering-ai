import pytest

from scripts import audit_tag_turn_orientation as screen


def test_mirror_only_changes_uv_and_reverses_handedness():
    source = screen.tag.build()
    mirrored = screen.mirror(source)
    doc, raw = screen.tag.parse(source)
    after, changed = screen.tag.parse(mirrored)
    assert doc == after and len(raw) == len(changed)
    node, = [n for n in doc["nodes"] if n.get("name") == screen.tag.TAG]
    attr = doc["meshes"][node["mesh"]]["primitives"][0]["attributes"]
    view = doc["bufferViews"][doc["accessors"][attr["TEXCOORD_0"]]["bufferView"]]
    start = view["byteOffset"]
    end = start + view["byteLength"]
    assert raw[:start] == changed[:start] and raw[end:] == changed[end:]
    assert screen.mirror(mirrored) == source
    assert screen.compare(mirrored)["signed_area_ratio"] == pytest.approx([-1]*9)
    assert screen.audit.channel.audit(mirrored)["max_midpoint_deg"] < 1e-9


def test_rigid_motion_changes_preserve_handedness():
    source = screen.tag.build()
    for candidate in (source, screen.audit.control.shifted(source, .003),
                      screen.audit.channel.control.build()[0]):
        assert screen.compare(candidate)["signed_area_ratio"] == pytest.approx([1]*9)
