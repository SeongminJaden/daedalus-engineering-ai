from itertools import combinations
import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_phase_cover import (
    AXES, FILE, HOLDOUT, SIGNS, cover, fixtures, load, midpoints, read, study,
)


def test_unresolved_is_not_a_certificate():
    r = cover(np.full(4, 1000.), np.zeros(2), depth=1)
    assert not r["leaves"] and len(r["unresolved"]) == 4


def test_cover_area_nonoverlap_and_corner_constraints():
    report = json.loads((ROOT/"workcell-web-400-phase-cover.json").read_bytes())
    prior = json.loads(read("workcell-web-400-overlay-holdout.json", HOLDOUT))
    overlay = load(read(FILE, prior["overlay_sha256"]))
    assert len(report["sites"]) == 36
    assert all(not r["unresolved"] for r in study()["sites"].values())
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        if name in prior["selected"]:
            target = midpoints(overlay, name)
        row = report["sites"][name]
        assert not row["unresolved"]
        pins = row["pin_center_um"]+1.25*SIGNS
        assert np.linalg.norm(pins, axis=1).max() < 20
        assert (room-pins@normals.T).min() > 15
        leaves = row["leaves"]
        assert sum(4*v["half_width_um"]**2 for v in leaves) == 25
        for a, b in combinations(leaves, 2):
            separation = abs(np.subtract(a["phase_center_um"], b["phase_center_um"]))
            assert separation.max() >= a["half_width_um"]+b["half_width_um"]
        for v in leaves:
            phase = v["phase_center_um"]+SIGNS*v["half_width_um"]
            assert phase.min() >= 0 and phase.max() <= 5
            jaws = v["jaw_center_um"]+SIGNS*v["half_width_um"]
            assert np.all((jaws-phase)%5 == 0)
            assert np.linalg.norm(jaws, axis=1).max() < 150
            assert abs(jaws@AXES.T-target).max()+14 < 100
            assert np.linalg.norm(jaws[:, None]-pins, axis=2).max()+28 < 80
