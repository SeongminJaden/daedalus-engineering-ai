import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_normal_audit import angles
from scripts.workcell_orientation_signals import FIELDS, ROOT, study, summarize, tilt


def test_threshold_and_invalid_values():
    values=[dict(zip(FIELDS,[5,5,5])),dict(zip(FIELDS,[5,5.001,5]))]
    result=summarize(values)
    assert result["000"]==result["010"]==1
    with pytest.raises(ValueError):
        summarize([dict(zip(FIELDS,[5,np.nan,0]))])


@pytest.mark.parametrize("edge_height,shade_angle,expected",[(0,0,"000"),(0,15,"010"),(.001,0,"001")])
def test_independent_signals_on_synthetic_patch(edge_height,shade_angle,expected):
    x,z=.015*np.array([np.cos(np.pi/16),np.sin(np.pi/16)])
    vertices=[[u,v,w] for u,v in [(-.04,0),(x+.00025,0),(x+.00225,edge_height)]
              for w in (-.04,.04)]
    mesh=trimesh.Trimesh(vertices=vertices,faces=[[0,1,2],[2,1,3],[2,3,4],[4,3,5]],process=False)
    a=np.deg2rad(shade_angle)
    normals=np.tile([np.sin(a),np.cos(a),0],(6,1))
    f,s=angles(mesh,[(x,z)],normals)[0]
    d=tilt(mesh,[0,0])[0]
    assert d==pytest.approx(np.degrees(np.arctan(edge_height*125)))
    assert summarize([dict(zip(FIELDS,[f,s,d]))])[expected]==1


def test_archive_counts_and_unique_sites():
    r=json.loads((ROOT/"workcell-orientation-signals-v1.json").read_bytes())
    assert len({(v["name"],v["site"]) for v in r["sites"]})==len(r["sites"])==576
    assert r["counts"]==summarize(r["sites"])
    assert r["counts"]["001"]==21
    for key,total in zip(FIELDS,[197,69,201]):
        assert sum(x[key]>5 for x in r["sites"])==total
    with pytest.raises(ValueError,match="archived"):
        study(ROOT/"complex-workcell-001.glb")
