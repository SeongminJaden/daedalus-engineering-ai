import json
import numpy as np
import pytest

from scripts.separator_intervals import DATA, control, project, study, union


def test_strict_projection_and_merging():
    tri = np.array([[[0.,0,0],[1.,1,2],[2.,0,0]]])
    assert project(tri,2,1)==[]
    assert project(tri,0,-1)==[]
    assert project(tri,1,1)==[(500,1500)]
    assert project(-tri,-1,-1)==[(-1500,-500)]
    assert union([(3,6),(0,2),(1,4),(9,10),(10,11)])==[[0,6],[9,11]]


def test_source_and_local_offset():
    assert study((DATA/"jacket-separator-001.glb").read_bytes())["union_mm"]==[]
    r = study(control())
    assert r==json.loads((DATA/"separator-intervals-control-v1.json").read_bytes())
    assert r["union_mm"]==r["cable_spans_mm"]["cable-4"]["below"]
    assert r["interior_length_mm"]==pytest.approx(140/3,abs=.001)
    assert r["end_length_mm"]==0
