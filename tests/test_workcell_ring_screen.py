import json
import math

import pytest

from scripts.workcell_diagonal_entry import ROOT
from scripts.workcell_ring_screen import screen, study


def test_visual_rule_ignores_shared_translation():
    assert screen([0,0], [20e-6,0]) == (20,True)
    assert not screen([0,0], [21e-6,0])[1]
    assert screen([.1,.1], [.1,.1]) == (0,True)
    with pytest.raises(ValueError):
        screen([math.nan, 0], [0,0])


def test_replay_and_missed_contacts():
    d = study()
    assert d == json.loads((ROOT/"workcell-ring-screen-400.json").read_bytes())
    assert len({(r["name"],r["scene"]) for r in d["rows"]}) == 72
    assert d["counts"]["source"]["accept_pass"] == 36
    assert d["counts"]["export"] == dict(accept_contact=2, accept_pass=7, reject_contact=17, reject_pass=10)
    assert min(r["separation_um"] for r in d["rows"] if r["contact"]) < 8
