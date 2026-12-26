import numpy as np
import pytest

from scripts.screen_web_mask_camera import audit, export, trace


def test_masked_surface_and_opaque_layer():
    tri = np.array([[[0., 0., 0.], [1., 0., 0.], [0., 0., 1.]]])
    uv = np.zeros((1, 3, 2))
    rays = np.array([[.2, .2], [.9, .9]])
    assert trace(tri, uv, np.array([[0]]), rays)["mask_revealed"] == 1
    assert trace(tri, uv, np.array([[255]]), rays)["mask_revealed"] == 0
    layers = np.concatenate([tri, tri+[0, 1, 0]])
    coords = np.concatenate([uv, np.ones_like(uv)*.5])
    assert trace(layers, coords, np.array([[0, 255]]), rays)["mask_blocked"] == 1


def test_workcell_mask_changes_camera_visibility():
    views = audit()["views"]
    assert views["axial"]["mask_revealed"] == 0
    assert 0 < views["side"]["mask_revealed"] < views["side"]["geometric_blocked"]
    assert views["side"]["geometric_blocked"] < views["side"]["rays"]


def test_export_is_pinned_and_never_overwrites(tmp_path):
    path = tmp_path / "fixture.glb"
    assert export(path)["submitted"] is False
    with pytest.raises(FileExistsError):
        export(path)
