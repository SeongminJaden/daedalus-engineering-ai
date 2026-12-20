import json

import numpy as np
import pytest
import trimesh

from scripts.replay_seam_bundle import ROOT, foreground, replay
from scripts.workcell_seam_diagnostics import study


def test_export_replay_and_wrong_bytes(tmp_path):
    directory = tmp_path / "bundle"
    study(directory)
    report = replay(directory)
    assert report == json.loads((ROOT / "workcell-seam-replay-v1.json").read_bytes())
    assert [row["affected_pixels"] for row in report["results"]] == [0,0,6,0,0,10,0,0,7,0,0,10]
    a, b = sorted(directory.iterdir())[:2]
    left, right = a.read_bytes(), b.read_bytes()
    a.write_bytes(right)
    b.write_bytes(left)
    with pytest.raises(ValueError, match="Digest mismatch"):
        replay(directory)
    b.write_bytes(right)
    a.write_bytes(left[:-1] + bytes([left[-1] ^ 1]))
    with pytest.raises(ValueError, match="Digest mismatch"):
        replay(directory)


def test_front_occlusion_and_empty_ray():
    vertices = []
    for y in (0., -.01):
        vertices.extend([[0, y, 0], [1, y, 0], [0, y, 1]])
    mesh = trimesh.Trimesh(vertices, [[0, 1, 2], [3, 4, 5]], process=False)
    rays = np.array([[[.2, .3], [.9, .9]]])
    assert foreground(mesh, rays, 0., 1e-6).item() == 0
    assert foreground(mesh, rays, -.01, 1e-6).item() == .5
