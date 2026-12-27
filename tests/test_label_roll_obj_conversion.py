import subprocess

import numpy as np
import pytest
import trimesh

from scripts import check_label_roll_obj_conversion as study


def test_triangle_matching_distinguishes_shift_and_winding():
    a = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], process=False)
    b = trimesh.Trimesh(vertices=np.asarray(a.vertices)+[0, 0, 1e-9], faces=[[2, 1, 0]], process=False)
    assert study.compare_meshes(a, b)["matched_triangles"] == 1
    b.apply_translation([0, 0, 1e-4])
    result = study.compare_meshes(a, b)
    assert result["matched_triangles"] == 0 and result["obj_unmatched"] == 1


def test_worker_timeout_is_not_suppressed(monkeypatch):
    def run(*args, **kwargs):
        assert kwargs["timeout"] == 120
        raise subprocess.TimeoutExpired(args[0], 120)
    monkeypatch.setattr(study.subprocess, "run", run)
    with pytest.raises(subprocess.TimeoutExpired):
        study.run()
