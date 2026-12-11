"""The correct joint frame alone cannot certify a moving cover."""
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_hinge_motion import check

REFERENCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/offset-hinge-413-source.glb"


def test_detached_cover_keeps_rest_pose_but_fails_attachment(tmp_path):
    scene = trimesh.load_scene(REFERENCE, process=False)
    detached = trimesh.Scene()
    hinge, _ = scene.graph["hinge"]
    detached.graph.update(frame_from=detached.graph.base_frame, frame_to="hinge", matrix=hinge)
    for node in ("base", "cover"):
        transform, mesh = scene.graph[node]
        detached.add_geometry(scene.geometry[mesh], node_name=node, geom_name=node, transform=transform)
    path = tmp_path / "detached.glb"
    path.write_bytes(detached.export(file_type="glb"))
    returned = trimesh.load_scene(path, process=False)
    for node in ("base", "cover"):
        original, _ = scene.graph[node]
        current, _ = returned.graph[node]
        np.testing.assert_allclose(current, original)
    assert check(REFERENCE, REFERENCE, .01, check_cover=True)["passes"]
    assert check(REFERENCE, path, .01)["passes"]
    result = check(REFERENCE, path, .01, check_cover=True)
    assert not result["passes"]
    assert result["reason"] == "Hinge carries no mesh vertices"


def test_rotating_base_passes_cover_check_but_fails_fixed_base(tmp_path):
    scene = trimesh.load_scene(REFERENCE, process=False)
    coupled = trimesh.Scene()
    hinge, _ = scene.graph["hinge"]
    coupled.graph.update(frame_from=coupled.graph.base_frame, frame_to="hinge", matrix=hinge)
    for node in ("base", "cover"):
        transform, mesh = scene.graph[node]
        coupled.add_geometry(scene.geometry[mesh], node_name=node, geom_name=node, parent_node_name="hinge",
                             transform=np.linalg.solve(hinge, transform))
    path = tmp_path / "coupled.glb"
    path.write_bytes(coupled.export(file_type="glb"))
    assert check(REFERENCE, REFERENCE, .01, check_base=True)["passes"]
    assert check(REFERENCE, path, .01, check_cover=True)["passes"]
    combined = check(REFERENCE, path, .01, check_cover=True, check_base=True)
    assert not combined["passes"]
    errors = combined["fixed_base_corner_error_mm"]
    assert errors["0"] < .00001
    assert 283 < errors["90"] < 284
