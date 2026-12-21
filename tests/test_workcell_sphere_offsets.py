import json
from itertools import product

import numpy as np

from scripts.workcell_sphere_offsets import PARENT, RADIUS, archive, check
from scripts.workcell_spherical_tip import ROOT


def test_edge_contact_and_inconclusive_cutoff():
    tri = np.array([[[500., 13., -5.], [500., 13., 5.], [501., 14., 5.]]])
    assert check(tri, [0, 0], depth=0)["status"] == "unresolved"
    assert check(tri, [0, 0])["status"] == "contact"
    assert check(tri, [-1, 0])["status"] == "clear"


def test_mixed_corner_labels_and_path():
    prior = archive("workcell-web-400-spherical-tip.json", PARENT)["cases"]["export"]["-100"]
    rows = json.loads((ROOT/"workcell-web-400-sphere-offsets.json").read_bytes())["rows"]
    assert set(rows) == {str(i) for i,r in enumerate(prior) if r["status"] == "unresolved"}
    for key, cases in rows.items():
        assert {(c["dy_mm"], c["dz_mm"]) for c in cases} == set(product((-.05, .05), (-1., 1.)))
        assert {c["status"] for c in cases} == {"clear", "contact"}
        for c in cases:
            if c["status"] == "clear":
                assert c["lower_mm"] > 0
            else:
                x, y, z = c["point_mm"]
                assert 25.5 <= x <= 1124.5
                assert np.hypot(y-783.4-c["dy_mm"], z-103+9*int(key)-c["dz_mm"]) < RADIUS
