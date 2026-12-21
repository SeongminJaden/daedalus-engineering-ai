import json

import numpy as np
import pytest

from scripts.workcell_probe_standoff import ROOT, axial_hit, inputs, profile, scene


def test_axial_interpolation_on_sloping_triangles():
    face = np.array([[0.,1.,0.],[2.,3.,0.],[0.,5.,4.]])
    tri = np.stack([face,face[::-1]+[0,2,0],face+[0,20,0]])
    assert axial_hit(tri,np.array([.25,10,1.])) == pytest.approx(4.25)


def test_profiles_and_off_axis_contacts():
    d = json.loads((ROOT/"workcell-web-400-probe-standoff.json").read_bytes())
    sweep,_ = inputs()
    tri = scene(ROOT/"complex-workcell-001.glb",sweep["sha256"]["source"])*1000
    assert profile(tri,.25) == d["cases"]["source"]
    for rows in d["cases"].values():
        assert len(rows) == 131
        for r in rows:
            assert r["corrected"]["axial_mm"]-r["original"]["axial_mm"] == pytest.approx(r["lift_mm"])
            for key in ("original","corrected"):
                assert r[key]["gap_mm"] <= r[key]["axial_mm"]+1e-9
            assert r["corrected"]["gap_mm"] > 0
    export = d["cases"]["export"]
    assert all(r["original"]["axial_mm"] > 0 for r in export)
    assert [r["x_mm"] for r in export if r["original"]["gap_mm"] < 0] == list(range(569,583))
