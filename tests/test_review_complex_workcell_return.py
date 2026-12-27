import json

import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.review_complex_workcell_return import control, review


def test_integrated_precision_control():
    actual = control()
    saved = json.loads((ROOT / "complex-workcell-review-control-v1.json").read_text())
    assert actual == saved
    assert actual["changed_surface_count"] == 36
    assert actual["changed_bushing_topology_count"] == 0
    assert actual["changed_ellipse_signs"] == 864
    assert actual["camera"]["status"] == "sampled"
    assert not actual["service_provenance_verified"]


def test_reject_unknown_source():
    with pytest.raises(ValueError, match="Unknown source"):
        review("unregistered.glb", b"")


def test_optional_color_review_on_identity():
    from scripts.compare_complex_camera_pair import source_bytes
    name = "complex-workcell-001.glb"
    result = review(name, source_bytes(name), include_colors=True, include_materials=True)
    assert result["colors"]["status"] == "sampled"
    assert result["colors"]["changed_points"] == 0
    assert result["colors"]["unassessed_nodes"] == []
    assert len(result["colors"]["nodes"]) == 36
    assert result["pbr_factors"]["changed_nodes"] == []
    assert result["materials"]["changed_nodes"] == []
    assert result["materials"]["unassessed_nodes"] == []
    assert all(r["changed_color_rays"] == 0 for r in result["camera_colors"])


def test_support_acceleration_review_and_source_guard():
    from scripts.compare_complex_camera_pair import source_bytes
    with pytest.raises(ValueError, match="registered source"):
        review("complex-workcell-001.glb", b"", support_accel_xz=[4, 0])
    with pytest.raises(ValueError, match="finite horizontal"):
        review("complex-workcell-002.glb", b"", support_accel_xz=[float("nan"), 0])
    name = "complex-workcell-002.glb"
    result = review(name, source_bytes(name), support_accel_xz=[4, 0])
    support = result["bushing_support"]
    assert support["source_sha256"] == result["source_sha256"]
    assert support["candidate_sha256"] == result["supplied_sha256"]
    assert support["source"] == support["candidate"]
    assert support["candidate"]["projected_load_margin_mm"] < support["candidate"]["projected_com_support_margin_mm"]
    assert not result["service_provenance_verified"]
