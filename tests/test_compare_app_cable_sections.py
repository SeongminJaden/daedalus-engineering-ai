import io

import pytest
import trimesh

from scripts.compare_app_cable_sections import compare, source_bytes


def test_identity_and_missing_strand():
    blob = source_bytes()
    good = compare(blob, 0.)
    assert all(r["source"]["count"] == 16 and r["status"] == "within_screen" for r in good["sections"])
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    scene.delete_geometry("cable-bundle-0002")
    bad = compare(scene.export(file_type="glb"), .1)
    assert all(r["supplied"]["count"] == 15 and r["max_error_mm"] is None for r in bad["sections"])


def test_shift_and_invalid_limit():
    blob = source_bytes()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    scene.apply_translation([0, .001, 0])
    result = compare(scene.export(file_type="glb"), .1)
    assert all(r["status"] == "outside_screen" for r in result["sections"])
    with pytest.raises(ValueError):
        compare(blob, float("nan"))


def test_crossing_strand_requires_correspondence_review():
    scene = trimesh.load_scene(io.BytesIO(source_bytes()), file_type="glb", process=False)
    scene.geometry["cable-bundle-0000"].apply_translation([0, .010, 0])
    result = compare(scene.export(file_type="glb"), .1)
    assert all(r["supplied"]["count"] == 16 and r["status"] == "review_correspondence"
               and r["max_error_mm"] is None for r in result["sections"])
