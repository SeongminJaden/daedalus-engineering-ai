import json
import pytest
from pathlib import Path

from scripts.audit_app_bin_access_controls import audit


def test_bin_controls_distinguish_loss_and_displacement():
    result = audit()
    controls = result["controls"]
    assert all(r["status"] == "within_screen" for r in controls["identity"]["sections"])
    assert all(r["status"] == "review_count" and r["supplied_count"] == 255
               for r in controls["missing"]["sections"])
    assert all(r["status"] == "outside_screen" and abs(r["max_bounds_error_mm"]-2) < .001
               for r in controls["shifted_2mm"]["sections"])
    assert controls["identity"]["corridor"]["passes_radius_screen"]
    assert controls["identity"]["corridor"]["minimum_envelope_distance_mm"] == pytest.approx(5)
    assert controls["shifted_2mm"]["corridor"]["minimum_envelope_distance_mm"] == pytest.approx(3)
    assert not controls["shifted_2mm"]["corridor"]["passes_radius_screen"]
    assert controls["missing"]["corridor"]["status"] == "review_missing_bins"
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-bin-access-controls-v1.json"
    assert result == json.loads(path.read_text())


def test_correspondence_handles_reordering_and_refuses_half_spacing():
    import numpy as np
    from scripts.compare_app_bin_aisles import registered_bounds

    a = np.array([[[0,0],[.01,.01]], [[.11,0],[.12,.01]]])
    b = a[::-1].copy()
    b[0, :, 0] += .002
    aligned = registered_bounds(a,b)
    assert aligned[0] == pytest.approx(a[0])
    assert aligned[1,:,0] == pytest.approx(a[1,:,0]+.002)
    b[0,:,0] += .053
    assert registered_bounds(a,b) is None
