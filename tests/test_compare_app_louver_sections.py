import io

import pytest
import trimesh

from scripts.compare_app_louver_sections import compare, source_bytes


def test_identity_and_missing_blade():
    source = source_bytes()
    assert all(r["status"] == "within_screen" for r in compare(source, 0)["sections"])
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    scene.delete_geometry("louver-0002")
    rows = compare(scene.export(file_type="glb"), .1)["sections"]
    assert all(r["supplied_count"] == 15 and r["max_error_mm"] is None for r in rows)


def test_shift_and_invalid_tolerance():
    source = source_bytes()
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    scene.apply_translation([.001, 0, 0])
    assert all(r["status"] == "outside_screen" for r in compare(scene.export(file_type="glb"), .1)["sections"])
    with pytest.raises(ValueError):
        compare(source, float("nan"))
