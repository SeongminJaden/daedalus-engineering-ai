from io import BytesIO

import numpy as np
import trimesh

from scripts.workcell_cable_codes import control
from scripts.workcell_jacket_scan import scan


def fixture():
    return trimesh.load_scene(BytesIO(control(False)), file_type="glb", process=False)


def test_probe_ignores_node_labels_and_applies_transforms():
    scene = trimesh.Scene()
    for i, part in enumerate(fixture().geometry.values()):
        shift = np.array([.01, .04, .08])
        scene.add_geometry(part.copy().apply_translation(-shift), node_name=f"anonymous-{i}",
                           transform=trimesh.transformations.translation_matrix(shift))
    assert scan(scene, [.025, .125]) == dict(scan(fixture(), [.025, .125]), unexpected_owner=48)


def test_foreground_blocker_changes_first_hit():
    scene = fixture()
    obstacle = trimesh.creation.box(extents=[.01, .004, .007])
    obstacle.visual.vertex_colors = [226, 110, 32, 255]
    scene.add_geometry(obstacle.apply_translation([.1,.025,.103]), node_name="occluder")
    measured = scan(scene, [.05,.1])
    assert measured["unexpected_owner"] == 3
    assert measured["best_correct"] == 45
    assert measured["missed"] == 0


def test_coincident_conflicting_codes_and_missed_station():
    scene = fixture()
    duplicate = scene.geometry["cable-0"].copy()
    duplicate.visual.vertex_colors = [226, 110, 32, 255]
    scene.add_geometry(duplicate, node_name="duplicate")
    result = scan(scene, [.05, .3])
    assert result["ambiguous"] == 3 and result["missed"] == 24
    assert sum(result["resolved_by_strand"]) == result["best_correct"] == 21
