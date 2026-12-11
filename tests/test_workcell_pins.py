"""Positive and negative spatial controls for the roller-pin search."""
import numpy as np
import trimesh

from scripts.measure_workcell_pins import box_candidates, shell_candidates


def test_displaced_renamed_pin_is_found_globally():
    pin = trimesh.creation.cylinder(radius=.006, height=.005)
    scene = trimesh.Scene()
    scene.add_geometry(pin, geom_name="renamed", node_name="relocated",
                       transform=trimesh.transformations.translation_matrix([.07, .02, .015]))
    assert box_candidates(scene.to_mesh().triangles, np.array([[0, 0, 0]])) == [0]
    _, matches = shell_candidates(scene, 7)
    assert len(matches) == 1
    assert np.allclose(matches[0]["center_m"], [.07, .02, .015])
    assert np.allclose(matches[0]["extents_mm"], [12, 12, 5])


def test_off_axis_pin_intersects_window_and_remote_rail_does_not():
    pin = trimesh.creation.cylinder(radius=.006, height=.005)
    pin.apply_translation([.022, .03, 0])
    rail = trimesh.creation.box([.5, .06, .02])
    rail.apply_translation([0, 0, .017])
    centers = np.zeros((1, 3))
    assert box_candidates(pin.triangles, centers)[0] > 0
    assert box_candidates(rail.triangles, centers) == [0]
    assert shell_candidates(trimesh.Scene(rail), 7)[1] == []
