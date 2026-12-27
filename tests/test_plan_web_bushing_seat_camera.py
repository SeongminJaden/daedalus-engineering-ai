import numpy as np
import pytest

from scripts import plan_web_bushing_seat_camera as study


def test_projection_center_and_invalid_camera():
    eye, aim = np.array([0., 1., 0.]), np.zeros(3)
    px = study.project(np.array([[0., 0., 0.]]), eye, aim)
    assert px[0] == pytest.approx([640, 360])
    with pytest.raises(ValueError):
        study.project(np.array([[0., 0., 0.]]), np.array([0., 0., 1.]), aim)
    with pytest.raises(ValueError):
        study.project(np.array([[0., 2., 0.]]), eye, aim)


def test_fixed_view_selection_retains_occlusion():
    result = study.audit()
    assert result["selected_view"] == "oblique" and not result["service_result"]
    rows = {r["view"]: r for r in result["views"]}
    assert rows["reverse"]["source_rays"].get("visible", 0) == 0
    assert rows["oblique"]["candidate_rays"]["visible"] == 30
    assert rows["oblique"]["projected_bbox_center_shift_px"] > 100
    for row in rows.values():
        assert sum(row["source_rays"].values()) == study.camera.GRID**2
        assert sum(row["candidate_rays"].values()) == study.camera.GRID**2
