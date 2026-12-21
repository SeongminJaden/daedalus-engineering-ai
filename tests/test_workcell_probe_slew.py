import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_probe_slew as slew


def test_carry_and_reverse():
    path = slew.trace(np.array([0.,10.,20.,30.,50.]),[0.,.2,.15,0.,0.],5)
    np.testing.assert_allclose(path,[[0,0],[10,0],[20,.1],[25,.15],[30,.15],[45,0],[50,0]])
    with pytest.raises(ValueError):
        slew.trace(np.arange(2),[0,1],0)


def test_contact_witness_and_clear_controls():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-slew.json").read_text())
    assert len(data["cases"]) == 20
    statuses = []
    for c in data["cases"]:
        assert c["geometry"]["source"]["lower_mm"] > 0
        g = c["geometry"]["export"]
        statuses.append(g["status"])
        if c["rate_mm_s"] >= 4:
            assert g["lower_mm"] > .0399
        if g["status"] == "possible_contact":
            shift = np.array(g["shift_mm"])
            assert np.all(abs(shift) <= data["xyz_error_mm"])
            gap = np.linalg.norm(g["center_mm"]+shift-g["vertex_mm"])-slew.scan.RADIUS
            assert gap == pytest.approx(g["upper_mm"])
            assert g["lower_mm"] <= gap < 0
    assert statuses.count("possible_contact") == 5 and statuses.count("unresolved") == 3


def test_inconclusive_box_is_not_a_contact():
    result = slew.clearance(lambda a,b:-1,np.array([[0,0,0]]),np.array([[0,0],[1,0]]),np.zeros(3))
    assert result["status"] == "unresolved"
