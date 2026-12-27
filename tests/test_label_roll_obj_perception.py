import numpy as np
from PIL import Image
from scripts.check_label_roll_obj_perception import sample


def test_uv_origin_and_clamping():
    image = Image.fromarray(np.array([[[255,0,0],[0,255,0]], [[0,0,255],[255,255,255]]], dtype=np.uint8))
    result = sample(np.array([[0.,0.],[0.,1.],[1.,1.],[2.,-1.]]), image)
    assert result.tolist() == [[0,0,255],[255,0,0],[0,255,0],[255,255,255]]
