import numpy as np
import pytest
import trimesh

from scripts import review_gate_mesh_contacts as contact


def test_triangle_box_separating_axes_and_touch():
    half = np.array([1., 1., 1.])
    crossing = np.array([[[-2., 0., 0.], [2., 0., 0.], [0., 2., 0.]]])
    touching = np.array([[[1., -.5, 0.], [1., .5, 0.], [2., 0., 0.]]])
    # Its AABB overlaps the box, but the triangle lies beyond x+y=2.
    diagonal = np.array([[[.5, 2., 0.], [2., .5, 0.], [2., 2., 0.]]])
    assert contact.triangle_box_hit(crossing, half)
    assert contact.triangle_box_hit(touching, half)
    assert not contact.triangle_box_hit(diagonal, half)
    assert not contact.triangle_box_hit(np.empty((0, 3, 3)), half)


def test_hollow_frame_and_containment():
    bars = []
    for center, size in (([0, 2, 0], [6, 1, 2]), ([0, -2, 0], [6, 1, 2]),
                         ([2, 0, 0], [1, 3, 2]), ([-2, 0, 0], [1, 3, 2])):
        mesh = trimesh.creation.box(extents=size)
        mesh.apply_translation(center)
        bars.append(mesh)
    frame = trimesh.util.concatenate(bars)
    assert not contact.triangle_box_hit(frame.triangles, np.array([.4, .4, .4]))
    assert not contact.winding_contains(frame.triangles, np.zeros(3))
    solid = trimesh.creation.box(extents=[4, 4, 4])
    assert not contact.triangle_box_hit(solid.triangles, np.ones(3) * .2)
    assert contact.winding_contains(solid.triangles, np.zeros(3))
    assert not contact.winding_contains(solid.triangles, np.array([3., 0., 0.]))


@pytest.fixture(scope="module")
def controls():
    return contact.measure(contact.gate.source_blob()), contact.measure(contact.bounds.obstruction_control())


def test_workcell_controls(controls):
    source, changed = controls
    assert source["status"] == changed["status"] == "measured"
    assert source["unexpected_hit_pairs"] == 0
    assert changed["unexpected_hit_pairs"] == 1
    hit, = [r for r in changed["pairs"] if r["stationary"] == "synthetic-obstruction"]
    assert hit["surface_samples"] == 134
    assert hit["first_hit_s"] == pytest.approx(.165)
    assert changed["unknown_pairs"] == 0


def test_non_box_moving_mesh_is_rejected():
    scene = trimesh.Scene()
    scene.add_geometry(trimesh.creation.icosphere(subdivisions=1),
                       node_name="transfer-gate", geom_name="sphere")
    scene.add_geometry(trimesh.creation.box(), node_name="transfer-pallet", geom_name="box")
    with pytest.raises(ValueError, match="bounding box"):
        contact.require_moving_boxes(scene)
