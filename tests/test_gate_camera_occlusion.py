import numpy as np
import trimesh

from scripts import study_gate_camera_occlusion as study
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.review_workcell_gate_return import NAMES, pose, read_scene


def test_slab_segment_and_parallel_cases():
    box = (np.zeros(3), np.ones(3), np.eye(3), np.zeros(3))
    assert study.intersects_segment(np.array([-2., 0, 0]), np.array([2., 0, 0]), box)
    assert not study.intersects_segment(np.array([-2., 2, 0]), np.array([2., 2, 0]), box)
    assert not study.intersects_segment(np.array([-3., 0, 0]), np.array([-2., 0, 0]), box)


def test_raised_view_distinguishes_delayed_gate_and_matches_triangles():
    from scripts.prepare_workcell_gate_transfer import build
    scene = read_scene(build("late"))
    gate, pallet = [pose(scene[n], .53) for n in NAMES]
    center, half, rotation, _ = gate
    transform = np.eye(4)
    transform[:3, :3], transform[:3, 3] = rotation, center
    mesh = trimesh.creation.box(extents=2*half, transform=transform)
    eye = np.asarray(study.EYES["raised"])
    pc, ph, pr, _ = pallet
    observed = []
    for y in (np.arange(study.GRID[1])+.5)/study.GRID[1]*2-1:
        for x in (np.arange(study.GRID[0])+.5)/study.GRID[0]*2-1:
            target = pc + pr @ np.array([x*ph[0], y*ph[1], -ph[2]])
            delta = target-eye
            distance = np.linalg.norm(delta)
            hit = first_hit(mesh.triangles, eye, delta/distance)
            observed.append(hit < distance-1e-9)
    assert observed == study.sample(scene, .53, eye)
    assert sum(observed) == 33
    rows = study.audit()["rows"]
    raised = next(r for r in rows if r["view"] == "raised" and r["time_s"] == .53)
    assert raised["source_occluded"] == 0 and raised["newly_occluded"] == 33
