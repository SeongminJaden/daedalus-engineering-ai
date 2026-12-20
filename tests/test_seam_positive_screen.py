import json

import numpy as np
import pytest

from scripts.seam_positive_screen import ROOT, retained, study
from scripts.workcell_seam_diagnostics import study as export


def test_two_endpoints_required_even_for_zero_normal_projection():
    edge = np.array([[0.,0.],[1.,0.]])
    normal = np.array([0.,1.])
    assert retained(edge,edge.copy(),normal)["collapsed"]
    partial = edge.copy()
    partial[1,0] += 1e-10
    assert not retained(edge,partial,normal)["collapsed"]
    assert retained(edge,edge+normal*2e-6,normal)["signed_separation_um"] == [2.,2.]
    with pytest.raises(ValueError):
        retained(edge,edge[:1],normal)


def test_positive_screen_keeps_depth_and_subdivision_separate(tmp_path):
    path = tmp_path / "controls"
    export(path)
    d = study(path)
    assert d == json.loads((ROOT/"workcell-seam-positive-screen-v1.json").read_bytes())
    assert d["counts"] == dict(clear=60,invalid_depth=24,hit=12)
    assert len(d["measurements"]) == 32
    assert sum(r["verdict"] == "hit" and not r["subdivision_flag"] for r in d["results"]) == 6
    for r in d["results"]:
        if r["verdict"] != "invalid_depth":
            assert d["measurements"][r["group"]]["collapsed"] == (r["positive_peak"] < .25)
