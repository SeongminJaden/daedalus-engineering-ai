import json
from pathlib import Path

import pytest

from scripts.audit_app_louver_aperture import aperture_at, audit


def test_fixed_ray_aperture_and_empty_geometry():
    assert aperture_at([[0., 1.], [2., 3.]], 1.5) == .5
    assert aperture_at([[0., 1.]], .5) == 0
    assert aperture_at([], 0.) is None


def test_normal_view_misses_oblique_access_loss():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-louver-aperture-v1.json"
    assert result == json.loads(path.read_text())
    for row in result["rows"]:
        if row["angle_deg"] == 0:
            assert row["source_ray_radius_mm"] == pytest.approx(5, abs=.001)
            assert row["shifted_passes_0_5mm"]
        else:
            assert row["source_ray_radius_mm"] == pytest.approx(.623, abs=.001)
            assert row["shifted_ray_radius_mm"] == pytest.approx(.187, abs=.001)
            assert row["source_passes_0_5mm"] and not row["shifted_passes_0_5mm"]
