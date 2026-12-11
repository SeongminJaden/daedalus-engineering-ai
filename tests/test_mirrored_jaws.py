import io

import numpy as np
import pytest
import trimesh

from scripts.prepare_mirrored_jaws import build, jaw, measure


def test_mirrored_instance_and_baked_control_have_equal_world_geometry():
    assert jaw().is_volume
    world = []
    for mode in ("mirrored", "baked", "unmirrored"):
        blob = build(mode)
        mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
        world.append(sorted(map(tuple, np.round(mesh.vertices, 7))))
        record = measure(blob)
        assert record["gap_mm"]["stem"] == pytest.approx(44)
        assert record["gap_mm"]["tip"] == pytest.approx(37 if mode == "unmirrored" else 30)
    assert world[0] == world[1] and world[0] != world[2]
