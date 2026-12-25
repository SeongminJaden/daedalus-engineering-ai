import io

import pytest
import trimesh

from scripts.compare_app_bin_aisles import compare, source_bytes


def test_source_and_missing_bin():
    blob = source_bytes()
    good = compare(blob, 0.)
    assert all(r["source"]["count"] == 256 and r["status"] == "within_screen" for r in good["sections"])
    assert all(abs(g-.01) < 1e-6 for r in good["sections"]
               for axis in r["source"]["projected_axis_gaps_m"] for g in axis)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    scene.delete_geometry("bin-stack-0002")
    bad = compare(scene.export(file_type="glb"), .1)
    assert all(r["supplied"]["count"] == 255 and r["max_bounds_error_mm"] is None for r in bad["sections"])


def test_registration_and_tolerance():
    blob = source_bytes()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    scene.apply_translation([.001, 0, 0])
    assert all(r["status"] == "outside_screen" for r in compare(scene.export(file_type="glb"), .1)["sections"])
    with pytest.raises(ValueError):
        compare(blob, float("nan"))
