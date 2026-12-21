import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_orthogonal import fixtures, lattice, study


def test_orthogonal_totals_and_control():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-jaw-orthogonal.json").read_bytes())
    assert data["pair_totals"]["source"] == [36]*25
    for origin, count in zip(data["origins_um"], data["pair_totals"]["export"], strict=True):
        assert count == (35 if origin[1] == 0 else 34)
    assert all(r["pair_passes"] >= r["four_passes"] for r in data["rows"])


def test_travel_boundary_by_direct_cartesian_search():
    for name, key, target, _, _, normals, room in fixtures():
        if name != "bushing-1-7" or key != "export":
            continue
        for x in range(5):
            for z in range(5):
                jaws = lattice(150, (x, z))
                pins = lattice(20, (x, z))
                valid = jaws[(abs(jaws-target[::2]) <= 95).all(axis=1)]
                clear = pins[(room-pins@normals.T >= 6).all(axis=1)]
                cost = np.linalg.norm(valid[:, None]-clear, axis=2).min()+10
                assert bool(cost <= 80) == (z == 0)
                if z == 0:
                    assert cost == 80
        return
    raise AssertionError("Missing archived site")
