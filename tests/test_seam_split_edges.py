import json

import numpy as np
import pytest
import trimesh

from scripts.seam_negative_control import subdivide
from scripts.seam_split_edges import ROOT, study
from scripts.workcell_seam_diagnostics import study as export


def test_each_subdivision_moves_only_the_selected_edge():
    mesh = trimesh.Trimesh([[0,0,0],[0,0,2],[2,0,2]], [[0,1,2]], process=False)
    for i in range(3):
        split = subdivide(mesh, i)
        np.testing.assert_array_equal(split.vertices[-1], mesh.vertices[[i,(i+1)%3]].mean(axis=0))
        np.testing.assert_allclose(split.area_faces, mesh.area/2)
        np.testing.assert_allclose(split.face_normals, np.repeat(mesh.face_normals, 2, axis=0))
    with pytest.raises(ValueError):
        subdivide(mesh, 3)


def test_only_seam_subdivision_changes_coverage(tmp_path):
    target = tmp_path / "bundle"
    export(target)
    result = study(target)
    assert result == json.loads((ROOT / "workcell-seam-split-edges-v1.json").read_bytes())
    seam, *others = result["cases"]
    alarms = [r for r in seam["results"] if r["status"] == "zero_alarm"]
    assert len(alarms) == 2
    assert all(-3.26 < r["normal_shift_um"] < -3.25 for r in alarms)
    assert len({digest for c in result["cases"] for digest in c["files"].values()}) == 18
    for c in others:
        assert len(c["results"]) == 48
        assert all(r["peak"] == r["normal_shift_um"] == 0 for r in c["results"])
