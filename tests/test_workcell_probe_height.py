import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_height import CENTER, PARENT, bracket, evaluate, probe


def test_known_flat_surface():
    tri = CENTER+np.array([[[-1,-13.495,-1],[1,-13.495,-1],[0,-13.495,1]]])
    row = evaluate(tri,2)
    assert row["gap_um"] == pytest.approx(-3)
    assert row["phase_fraction_88"] == 1
    lo,hi = bracket(lambda h: evaluate(tri,h)["gap_um"]<=0)
    assert lo-1e-8 <= 5 <= hi+1e-8
    assert not evaluate(tri,6)["windows_mm"]
    with pytest.raises(ValueError):
        bracket(lambda h: True)


def test_off_row_contact_after_row_loss():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-height.json").read_text())
    assert data["parent_sha256"] == PARENT
    parent = probe.archive("workcell-web-400-probe-sections.json",PARENT)
    assert all(r["gap_um"]>0 for r in data["cases"]["source"]["samples"])
    case = data["cases"]["export"]
    rows = {r["lift_um"]:r for r in case["samples"]}
    assert rows[0]["windows_mm"] == parent["cases"]["export"]["contact_z_offsets_mm"]["569"]
    assert rows[0]["phase_fraction_88"] == 1 > rows[1]["phase_fraction_88"]
    assert rows[5]["windows_mm"] and not rows[6]["windows_mm"]
    assert rows[6]["nearest_dx_mm"] > .24
    assert rows[6]["gap_um"] < rows[7]["gap_um"] < 0 < rows[8]["gap_um"]
    for name,low in (("full_phase_88",0),("any_row_hit",5),("sphere_contact",7)):
        a,b = case["loss_brackets_um"][name]
        assert low < a < b < low+1 and b-a < 1e-5
