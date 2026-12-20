import json

import numpy as np
import pytest

from scripts.jacket_separator_camera import PLANE, project
from scripts.jacket_separator_position import DATA, OFFSETS, SOURCE, measure, views


def test_plane_stays_fixed_and_blocker_moves_with_parallax():
    c = np.array([.575,1.240,.0915])
    shifted = c+[.004,0,.001]
    p = np.array([[.508,PLANE,.0895],[.508,.765,.0895]])
    shift = project(p,shifted)-project(p,c)
    assert np.allclose(shift[0],0,atol=1e-15)
    expected = np.array([.004,.001])*(PLANE-.765)/(1.240-.765)
    assert np.allclose(shift[1],expected,atol=1e-15)
    with pytest.raises(ValueError):
        next(views(None,None,16,offset_mm=(np.nan,0)))


def test_camera_shift_controls():
    ref = json.loads((DATA/"jacket-separator-position-v1.json").read_bytes())
    rows = {tuple(r["offset_xz_mm"]):r for r in ref["rows"]}
    assert set(rows)==set(OFFSETS)
    assert all(not any(r["source_alerts"]) for r in rows.values())
    assert rows[0,0]["candidate_alerts"] == [240]*4
    assert rows[4,0]["candidate_alerts"] == [240,240,0,240]
    assert rows[0,1]["candidate_alerts"] == [240,240,104,240]
    assert measure(DATA/"complex-workcell-001.glb",SOURCE,16,(4,0),ref["views"]) == [0]*4


def test_sampling_sensitivity():
    d = json.loads((DATA/"jacket-separator-position-32-v1.json").read_bytes())
    assert d["samples_per_axis"] == 32
    rows = {tuple(r["offset_xz_mm"]):r for r in d["rows"]}
    assert rows[0,-1]["source_alerts"] == [0,0,240,0]
    assert rows[0,1]["candidate_alerts"] == [240,240,132,240]
    assert rows[4,0]["candidate_alerts"] == [240,240,0,240]
