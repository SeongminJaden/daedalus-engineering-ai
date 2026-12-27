import numpy as np
import pytest

from scripts import screen_beta_camera_extrinsics as study


def test_camera_offset_can_mimic_mesh_changes():
    report = study.controls()
    assert not report["service_result"]
    for name in ("web_identity", "app_identity"):
        minus, zero, plus = report[name]["rows"]
        assert zero["source_cells"] > 0 and zero["lost"] == zero["gained"] == 0
        assert zero["max_paired_depth_error_mm"] == pytest.approx(0)
        assert minus["lost"] > 0 and plus["lost"] > 0
    assert report["web_shifted"]["rows"][1]["lost"] > 0


def test_near_plane_clips_crossing_triangles():
    parts = {"crossing": (np.array([[0., 0., 1.], [1., 0., 1.], [0., 1., -1.]]),
                          np.array([[0, 1, 2]])),
             "behind": (np.array([[0., 0., -1.], [1., 0., -1.], [0., 1., -1.]]),
                        np.array([[0, 1, 2]]))}
    projected = study.project_scene(parts, [0., 0., 0.], [0., 0., 1.], [0., 1., 0.])
    assert "behind" not in projected
    vertices, faces = projected["crossing"]
    assert len(faces) == 2 and np.all(vertices[faces, 2] > 0)


def test_receipt_guards_and_camera_bounds():
    with pytest.raises(ValueError):
        study.review_web({}, study.case.build())
    result = study.review_app({}, {}, b"{}", b"", "2026-12-27T19:00:00+09:00")
    assert result["status"] == "review_required" and result["measurement"] is None
    with pytest.raises(ValueError, match="offsets"):
        study.measure({"x": None}, {"x": None}, "x", [0, 0, 0], [0, 0, 1], [0, 1, 0], (6.,))
