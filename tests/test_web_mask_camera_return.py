from PIL import Image
import pytest

from scripts.compare_web_mask_camera import controls, preview, review


def test_identity_and_opaque_controls():
    result = controls()
    identity, opaque = result["identity"], result["opaque"]
    assert identity["status"] == opaque["status"] == "measured"
    assert identity["views"]["side"]["through_mask_to_through_mask"] == 192
    assert opaque["views"]["side"]["through_mask_to_blocked"] == 192
    assert identity["changes"]["side"]["grid_bounds_xy"] is None
    assert opaque["changes"]["side"]["changed_rays"] == 192
    assert opaque["changes"]["side"]["grid_bounds_xy"] is not None
    shifted = result["shifted_3mm"]
    assert shifted["changes"]["axial"]["changed_rays"] > 0
    assert shifted["candidate_sha256"] != identity["candidate_sha256"]
    assert opaque["geometry"]["ordered_corner_max_displacement_mm"] == 0
    assert shifted["geometry"]["ordered_corner_max_displacement_mm"] == pytest.approx(3)
    assert opaque["geometry"]["source"] == opaque["geometry"]["candidate"]
    assert not result["service_result"]


def test_invalid_candidate_stays_unresolved():
    result = review(b"invalid")
    assert result["status"] == "unresolved"
    assert result["views"] == {}


def test_synthetic_preview_renders(tmp_path):
    path = tmp_path / "control.png"
    assert preview(path)["service_result"] is False
    with Image.open(path) as image:
        assert image.size == (554, 448)
        assert image.getpixel((375, 231)) != (255, 255, 255)
