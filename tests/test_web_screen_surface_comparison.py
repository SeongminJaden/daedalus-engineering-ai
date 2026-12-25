import pytest

from scripts.compare_web_screen_surface import compare, missing_face_control
from scripts.prepare_web_occlusion_workcell import prepare


def test_screen_identity_and_missing_face():
    source, omission = prepare()
    same = compare(source)
    assert same["status"] == "within_screen"
    assert same["source_to_supplied_mm"] < 1e-6
    damaged = compare(missing_face_control(source))
    assert damaged["status"] == "review"
    assert "boundary_edges" in damaged["changed_topology"]
    assert damaged["source_to_supplied_mm"] > 3
    assert damaged["supplied_to_source_mm"] < 1e-6
    assert compare(omission)["status"] == "unresolved"


def test_screen_tolerance_rejects_invalid_values():
    source, _ = prepare()
    for tolerance in (-1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compare(source, tolerance)
