from types import SimpleNamespace

import numpy as np
import pytest

from scripts.check_label_roll_obj_texture import object_arrays, index_control, compare_image
from PIL import Image
import io


def test_separate_obj_index_spaces_and_offset_control():
    obj = "o plain\nv 2 2 2\no spool\nv 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nf 2/2 3/3 4/4\n"
    positions, uv, faces, start, uv_start = object_arrays(obj, "spool")
    source = SimpleNamespace(vertices=positions, faces=np.array([[0,1,2]]),
                             visual=SimpleNamespace(uv=uv))
    row = index_control(source, positions, uv, faces, start, uv_start)
    assert row["original"]["invalid_uv_corners"] == 1
    assert row["correction"]["subtracted_index_offset"] == 1
    assert row["correction"]["result"]["invalid_uv_corners"] == 0
    assert row["correction"]["result"]["max_valid_uv_error"] == 0
    with pytest.raises(ValueError):
        object_arrays(obj, "missing")


def test_pixel_difference_is_measured():
    src = Image.new("RGB", (2, 2), (10, 20, 30))
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), (11, 20, 30)).save(buf, format="PNG")
    assert compare_image(src, buf.getvalue()) == dict(same_shape=True, identical=False, max_channel_error=1)
