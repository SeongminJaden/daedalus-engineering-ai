import json
from pathlib import Path

import pytest

from scripts.audit_web_screen_control_matrix import audit


@pytest.fixture(scope="module")
def matrix():
    return audit()


def test_controls_separate_geometry_and_visibility(matrix):
    controls = matrix["controls"]
    identity = controls["identity"]
    assert identity["bounds"]["max_axis_error_mm"] == 0
    assert all(row["difference_mm"] == 0 for row in identity["clearance"]["rows"])
    omitted = controls["screen_omitted"]
    assert omitted["clearance"]["status"] == "unresolved"
    assert omitted["connectivity"]["missing"] == ["inspection-screen"]
    assert omitted["visibility"]["rows"][0]["transitions"] == {"occluded_to_visible": 25}
    shifted = controls["screen_shifted_2mm"]
    assert shifted["bounds"]["max_axis_error_mm"] == pytest.approx(2)
    assert not shifted["connectivity"]["missing"]
    assert any(abs(row["difference_mm"]) > 1 for row in shifted["clearance"]["rows"])
    assert all("occluded_to_visible" not in row["transitions"] for row in shifted["visibility"]["rows"])


def test_archive_matches_regeneration(matrix):
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-screen-control-matrix-v1.json"
    assert matrix == json.loads(path.read_text())
