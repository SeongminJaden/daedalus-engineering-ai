import numpy as np

from scripts.check_web_label_roll_zip import first_hit, front_faces


def test_culling_removes_reversed_occluder_only():
    eye = np.array([0., 0., 2.])
    ray = np.array([0., 0., -1.])
    target = np.array([[-1., -1., 0.], [1., -1., 0.], [0., 1., 0.]])
    blocker = target[::-1] + [0., 0., 1.]
    scene = np.stack([blocker, target])
    assert first_hit(scene, eye, ray) == 1.
    assert first_hit(scene[front_faces(scene, eye)], eye, ray) == 2.
    assert front_faces(scene, -eye).tolist() == [True, False]
