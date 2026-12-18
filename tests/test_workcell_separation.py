import io
import json

import pytest
import trimesh

from scripts.workcell_separation import LEVELS_MM, ROOT, ROSTER, build, fixture, gap_mm, measure, parse


def test_only_bushing_translations_change():
    parent, original = parse((ROOT/"complex-workcell-001.glb").read_bytes())
    blob, report = fixture()
    document, binary = parse(blob)
    assert report == json.loads((ROOT/"workcell-separation-001.json").read_bytes())
    assert report["triangles"] == 167370 and binary == original
    for node in document["nodes"]:
        if node["name"] in ROSTER:
            assert node.pop("translation") == [0., gap_mm(node["name"])/1000, 0.]
    assert document == parent
    for station in range(9):
        assert sorted(gap_mm(f"bushing-{tray}-{station}") for tray in range(4)) == list(LEVELS_MM)


def test_detect_local_open_base_and_missing_part():
    scene = trimesh.load_scene(io.BytesIO(build()), file_type="glb", process=False)
    part = scene.geometry["bushing-3-0"]
    part.update_faces(part.face_normals[:, 1] > -.99)
    groups = measure(scene.export(file_type="glb"))["by_assigned_gap_mm"]
    assert [r["name"] for rows in groups.values() for r in rows if not r["closed_screen"]] == ["bushing-3-0"]
    scene.delete_geometry("bushing-3-0")
    with pytest.raises(ValueError, match="missing"):
        measure(scene.export(file_type="glb"))


def test_original_workcell_cannot_confirm_assigned_translations():
    groups = measure((ROOT/"complex-workcell-001.glb").read_bytes())["by_assigned_gap_mm"]
    assert sum(r["nearest_level_matches"] for rows in groups.values() for r in rows) == 9
