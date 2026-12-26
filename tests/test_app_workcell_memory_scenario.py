import pytest

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.screen_app_workcell_memory_scenario import screen


def fixture():
    return dict(schema="daedalus.app_complex_workcell_preflight.v1", cases=[
        dict(file=name, sha256=sha, input_limits=dict(triangles=10),
             hypothetical_payload_bytes=100) for name, sha in PINS.items()])


def test_capacity_boundary_and_reserve():
    result = screen(fixture(), 1000, 100, 200, 60)
    assert all(c["margin_bytes"] == 0 and c["status"] == "within_model" for c in result["cases"])
    assert all(c["max_bytes_per_triangle"] == 60 for c in result["cases"])
    assert screen(fixture(), 1000, 100, 200, 61)["cases"][0]["status"] == "exceeds_model"
    assert result["gpu_fit_verified"] is False


def test_rejects_incomplete_or_invalid_scenario():
    with pytest.raises(ValueError):
        screen(fixture(), 100, 100, 0, 0)
    with pytest.raises(ValueError):
        screen(fixture(), 100, 0, 0, -1)
    data = fixture()
    data["cases"].pop()
    with pytest.raises(ValueError, match="roster"):
        screen(data, 100, 0, 0, 0)
