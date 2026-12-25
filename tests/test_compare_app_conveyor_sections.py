import io

import pytest
import trimesh

from scripts.compare_app_conveyor_sections import compare, source_bytes


def scene():
    return trimesh.load_scene(io.BytesIO(source_bytes()), file_type="glb")


def test_identity():
    result = compare(source_bytes(), 0.1)
    assert result["passes_section_screen"]
    assert [r["source"]["count"] for r in result["sections"]] == [8, 8, 8]
    assert all(r["max_gap_error_mm"] == 0 for r in result["sections"])


def test_missing_roller_is_not_paired():
    changed = scene()
    changed.delete_geometry("conveyor-0002")
    result = compare(changed.export(file_type="glb"), 0.1)
    assert not result["passes_section_screen"]
    for row in result["sections"]:
        assert row["returned"]["count"] == 7
        assert max(row["returned"]["gaps_m"]) == pytest.approx(.06, abs=1e-7)
        assert row["max_edge_error_mm"] is None


def test_translation_preserves_count_but_fails_registration():
    changed = scene()
    changed.apply_translation([.001, 0, 0])
    result = compare(changed.export(file_type="glb"), 0.1)
    assert not result["passes_section_screen"]
    assert all(r["max_edge_error_mm"] == pytest.approx(1, abs=.001) for r in result["sections"])


@pytest.mark.parametrize("tol", [0, -1, float("nan"), float("inf")])
def test_invalid_tolerance(tol):
    with pytest.raises(ValueError):
        compare(source_bytes(), tol)
