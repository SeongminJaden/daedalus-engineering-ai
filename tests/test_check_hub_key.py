import numpy as np
import pytest
import trimesh

from scripts.check_hub_key import area, load


def test_flat_wall_at_key_limit():
    wall = trimesh.Trimesh(
        np.array([[-2, -2, 1], [2, -2, 1], [2, 2, 1], [-2, 2, 1]]) / 1000,
        [[0, 1, 2], [0, 2, 3]], process=False)
    box = np.array([[-1, -1, -1], [1, 1, 1]])
    assert area(wall, box, 0, 0.1) == 0
    assert area(wall, box, -100, 0.1) == 0
    assert area(wall, box, 100, 0.1) == pytest.approx(1.9998 ** 2)


def test_unverified_input(tmp_path):
    path = tmp_path / "wrong.glb"
    path.write_bytes(b"other")
    with pytest.raises(ValueError, match="Unexpected"):
        load(path, "0" * 64)
