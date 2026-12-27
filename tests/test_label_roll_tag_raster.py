import numpy as np
import pytest
from PIL import Image
from scripts.check_label_roll_tag_raster import raster, score


def test_unknown_face_is_not_scored_as_correct():
    vertices = np.array([[0,0,0],[1,0,0],[1,0,1],[0,0,1]])
    faces = np.array([[0,1,2],[0,2,3]])
    uv = np.array([[[0,0],[1,0],[1,1]],[[0,0],[1,1],[0,1]]])
    image = Image.new("RGB",(2,2),(20,30,40))
    ref = raster(vertices,faces,uv,[True,True],image,8)
    observed = raster(vertices,faces,uv,[False,False],image,8)
    result = score(ref,observed)
    assert result["covered_pixels"] == result["unknown_pixels"] == 64
    assert result["known_pixels"] == 0 and result["max_channel_error"] is None


def test_degenerate_plane_rejected():
    with pytest.raises(ValueError):
        raster([[0,0,0],[1,0,0],[2,0,0]],[[0,1,2]],np.zeros((1,3,2)),
               [True],Image.new("RGB",(1,1)))


def test_color_changes_are_counted_only_where_both_are_known():
    vertices = np.array([[0,0,0],[1,0,0],[1,0,1],[0,0,1]])
    faces = np.array([[0,1,2],[0,2,3]])
    uv = np.zeros((2,3,2))
    ref = raster(vertices,faces,uv,[True,True],Image.new("RGB",(1,1),(10,20,30)),8)
    observed = raster(vertices,faces,uv,[True,False],Image.new("RGB",(1,1),(11,20,30)),8)
    result = score(ref,observed)
    assert result["changed_known_pixels"] == result["known_pixels"] > 0
    assert result["unknown_pixels"] > 0 and result["max_channel_error"] == 1
