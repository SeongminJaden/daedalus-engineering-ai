import numpy as np
import pytest

from scripts.audit_web_pin_surface_proximity import nearest


def test_nearest_triangle_not_just_nearest_centroid():
    triangles = np.array([[[0,0,0],[10,0,0],[0,10,0]],
                          [[1,1,2],[2,1,2],[1,2,2]]], dtype=float)
    distances, indices = nearest(np.array([[1,1,.25],[1,1,1.75]]), triangles)
    assert distances == pytest.approx([.25,.25])
    assert indices.tolist() == [0,1]


def test_invalid_triangles_rejected():
    with pytest.raises(ValueError):
        nearest(np.array([[0.,0,0]]), np.empty((0,3,3)))


def test_pinned_proximity_controls_regenerate():
    import json
    from pathlib import Path
    from scripts.audit_web_pin_surface_proximity import audit

    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-pin-surface-proximity-v1.json"
    assert result == json.loads(path.read_text())
    for row in result["pins"].values():
        assert row["source"]["min_mm"] > 3.9
        assert row["channel_dropped"]["min_mm"] < 1e-6
        assert row["channel_dropped"]["vertices_within_0_1mm"] == 50
