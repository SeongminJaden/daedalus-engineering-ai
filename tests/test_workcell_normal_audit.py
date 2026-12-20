import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_normal_audit import ROOT, angles, study


def test_topmost_triangle_and_nonuniform_interpolation():
    vertices=[[0,0,0],[0,0,1],[1,0,0],[0,1,0],[0,1,1],[1,1,0]]
    mesh=trimesh.Trimesh(vertices=vertices,faces=[[0,1,2],[3,4,5]],process=False)
    normals=np.array([[0,1,0]]*5+[[1,0,0]])
    face,shading=angles(mesh,[(.25,.5)],normals)[0]
    assert face==0
    assert shading==pytest.approx(np.degrees(np.arctan(1/3)))
    with pytest.raises(ValueError,match="Missing"):
        angles(mesh,[(2,2)])
    with pytest.raises(ValueError,match="Invalid normal"):
        angles(mesh,[(.25,.5)],np.zeros_like(normals))


def test_archive_decision_counts_and_identity():
    r=json.loads((ROOT/"workcell-normal-audit-v1.json").read_bytes())
    rows=r["sites"]
    assert len({(x["name"],x["site"]) for x in rows})==len(rows)==576
    assert all(x["source_face_deg"]==0 for x in rows)
    assert sum(x["export_face_deg"]>5>=x["export_interpolated_deg"] for x in rows)==r["only_face"]==155
    assert sum(x["export_interpolated_deg"]>5>=x["export_face_deg"] for x in rows)==r["only_interpolated"]==27
    with pytest.raises(ValueError,match="archived"):
        study(ROOT/"complex-workcell-001.glb")
