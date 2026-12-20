import json

import numpy as np
import trimesh

from scripts.seam_negative_control import ROOT, study, subdivide
from scripts.workcell_seam_diagnostics import study as export


def test_subdivision_preserves_oriented_area_before_encoding():
    source = trimesh.Trimesh([[0,0,0],[1,2,3],[2,1,0]], [[0,1,2]], process=False)
    split = subdivide(source)
    assert len(split.faces) == 2
    np.testing.assert_allclose(split.area_faces, source.area/2)
    np.testing.assert_allclose(split.face_normals, np.repeat(source.face_normals, 2, axis=0))


def test_independent_zero_can_fail_alongside_positive(tmp_path):
    target = tmp_path / "controls"
    export(target)
    report = study(target)
    assert report == json.loads((ROOT / "workcell-seam-negative-control-v1.json").read_bytes())
    assert len(set(report["split_files"].values())) == 6
    rows = report["results"]
    assert len(rows) == 48 and sum(r["valid"] for r in rows) == 40
    alarms = [r for r in rows if r["status"] == "zero_alarm"]
    assert len(alarms) == 2 and all(r["positive_missed"] for r in alarms)
    assert sum(r["positive_missed"] for r in rows) == 4
    assert sum(r["detected"] is False for r in rows) == 36
    assert all(r["detected"] is None for r in rows if r["status"] != "accepted")
