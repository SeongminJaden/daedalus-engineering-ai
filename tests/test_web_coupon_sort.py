import numpy as np
import pytest

from scripts.web_coupon_sort import build, inspect, load


def test_shared_plate_registration():
    raw = build()
    assert raw == build()
    scene = load(raw)
    assert len(scene.graph.nodes_geometry) == 149
    assert scene.graph['forward'][1] == scene.graph['reverse'][1]
    assert sum(len(scene.geometry[scene.graph[n][1]].faces)
               for n in scene.graph.nodes_geometry) == 500218
    assert len(list(inspect(scene))) == 2
    scene.geometry['coupon'].visual.uv[:, 0] += 10/640
    with pytest.raises(ValueError, match='Notch mismatch'):
        list(inspect(scene))


def test_lost_half_turn():
    scene = load(build())
    pose = np.eye(4)
    pose[:3, 3] = [.75, .80, -.2]
    scene.graph.update(frame_to='reverse', matrix=pose, geometry='coupon')
    with pytest.raises(ValueError, match='Bore mismatch'):
        list(inspect(scene))
