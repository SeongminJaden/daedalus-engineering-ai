import json
from itertools import product

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_origins import lattice, study


def test_grid_boundary_and_periodicity():
    for origin in ((0, 0), (1, 4), (-2, 3)):
        points = lattice(20, origin)
        expected = {(x, z) for x, z in product(range(-20, 21), repeat=2)
                    if x*x+z*z <= 400 and (x-origin[0])%5 == (z-origin[1])%5 == 0}
        assert set(map(tuple, points)) == expected
        assert np.array_equal(points, lattice(20, np.array(origin)+5))


def test_paired_grid_origins():
    data = study()
    saved = json.loads((ROOT/"workcell-web-400-jaw-origins.json").read_bytes())
    assert data == saved
    for scenario, expected in zip(data["scenarios"], [(31, 32), (30, 31), (29, 29)], strict=True):
        assert scenario["passes"]["source"] == [36]*25
        totals = scenario["passes"]["export"]
        assert (min(totals), max(totals)) == expected
        rows = [r for r in scenario["rows"] if r["jaws"] == "export"]
        for origin, count in zip(scenario["origins_um"], totals, strict=True):
            assert sum(origin not in r["failures"] for r in rows) == count
        for row in rows:
            assert row["passes"] == 25-len(row["failures"])
            assert (row["worst"]["status"] == "pass") == (row["passes"] == 25)
