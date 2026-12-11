import pytest
import trimesh

from scripts.measure_workcell_pick_clearance import measure


@pytest.mark.parametrize("distance", [.040, .046])
def test_outer_radius_ignores_target_and_obstacles_above_sweep(distance):
    scene = trimesh.Scene()
    for name, position, size in [
        ("target", [0, .78, 0], [.01, .02, .01]),
        ("wall", [distance + .001, .79, 0], [.002, .08, .04]),
        ("overhead", [0, .86, 0], [.02, .01, .02]),
    ]:
        part = trimesh.creation.box(size)
        part.apply_translation(position)
        scene.add_geometry(part, geom_name=name, node_name=name)
    [row] = measure(scene, {"target": [0., 0.]})
    assert row["obstacle"] == "wall"
    assert row["radius_mm"] == pytest.approx(distance * 1000)
