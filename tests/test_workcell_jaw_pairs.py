import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_pairs import ANGLES, AXES, fixtures, lattice, study


def test_rank_against_all_direction_baseline():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-jaw-pairs.json").read_bytes())
    assert [r["worst_count"] for r in data["rows"]] == [34, 34, 34, 33, 33, 32]
    assert len({tuple(r["angles_deg"]) for r in data["rows"]}) == 6
    for r in data["rows"]:
        assert r["source_counts"] == [36]*25
        assert r["unavoidable_omissions"] == sum(r["export_counts"])-29*25
        for i, count in enumerate(r["export_counts"]):
            assert 36-count == sum(i in f for f in r["failed_origins_by_site"].values())


def test_worst_omission_with_direct_pin_enumeration():
    data = json.loads((ROOT/"workcell-web-400-jaw-pairs.json").read_bytes())
    sites = {name:(target, normals, room) for name, key, target, _, _, normals, room in fixtures()
             if key == "export"}
    for r in data["rows"]:
        w = r["worst_omission"]
        origin = data["origins_um"][w["origin_index"]]
        target, normals, room = sites[w["name"]]
        jaws, pins = lattice(150, origin), lattice(20, origin)
        clear = pins[(room-pins@normals.T >= 6).all(axis=1)]
        close = (np.linalg.norm(jaws[:, None]-clear, axis=2) <= 70).any(axis=1)
        peaks = abs(jaws@AXES.T-target)+5
        selected = np.isin(ANGLES, r["angles_deg"])
        feasible = close & (peaks[:, selected] <= 100).all(axis=1)
        assert peaks[feasible][:, ~selected].max(axis=1).min() == pytest.approx(w["minimum_omitted_peak_um"])
