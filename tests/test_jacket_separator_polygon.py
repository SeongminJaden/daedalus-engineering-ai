import json

import numpy as np
import pytest

from scripts.jacket_separator_polygon import DATA, NX, NZ, integrate, study


def test_crossing_edges_duplicate_faces_and_degenerate_triangle():
    # Two half-squares with opposite slopes cover 75 of the 100 square units.
    a = [[2,2],[12,2],[2,12]]
    b = [[2,2],[12,2],[12,12]]
    flat = [[1,1],[1,2],[1,3]]
    faces = np.array([a,b,a[::-1],flat],float)
    assert np.allclose(integrate(faces),NX*NZ-75,rtol=0,atol=1e-10)


def test_moving_crop_clips_rectangle():
    uv = np.array([[[0,0],[10,0],[0,10]],[[10,0],[10,10],[0,10]]],float)
    length = 10-np.arange(16)/16
    assert integrate(uv) == pytest.approx(NX*NZ-np.outer(length,length),abs=1e-10)
    assert np.all(integrate(uv+100)==NX*NZ)


def test_source_subset_and_sampling_disagreement():
    local = study(DATA/"jacket-separator-001.glb")
    archive = json.loads((DATA/"jacket-separator-polygon-v1.json").read_bytes())
    for a,b,c in zip(local["source"],local["candidate"],archive["source"],strict=True):
        assert a["area_px2"] == pytest.approx(b["area_px2"],abs=1e-8)
        assert a["area_px2"] == pytest.approx(c["area_px2"],abs=1e-8)
    source = {tuple(r["offset_xz_mm"]):r for r in archive["source"]}
    assert source[0,-1]["alerts"] == 0 and source[0,-1]["alerts_32"] == 240
    export = {tuple(r["offset_xz_mm"]):r for r in archive["candidate"]}
    assert export[0,1]["alerts"] == 120
    assert export[0,8]["alerts"] == 0
