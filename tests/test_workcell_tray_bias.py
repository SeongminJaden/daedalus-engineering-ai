import json

import numpy as np
import pytest

from scripts.workcell_tray_bias import ROOT, study, sweep


def test_opposing_constraints_cannot_both_block():
    normals = np.array([[1., 0.], [-1., 0.]])
    slack = np.array([[4., 10.], [10., 4.]])
    result = sweep(slack, normals, 5)
    assert result["guaranteed_clear"] == 0
    assert result["worst_clear"] == 1
    assert np.linalg.norm(result["bias_xz_um"]) == pytest.approx(5)
    with pytest.raises(ValueError):
        sweep(slack, normals*2, 5)


def test_oblique_contact_and_constant_cases():
    normal = np.array([[.6, .8]])
    assert sweep(np.array([[5.],[6.],[-7.]]), normal, 5)["worst_clear"] == 1
    assert sweep(np.array([[7.],[-7.]]), normal, 5)["worst_clear"] == 1


def test_source_and_archived_export():
    source = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert all(min(t["exact_center_gaps_um"]) > 0 for t in source["trays"])
    export = json.loads((ROOT/"workcell-tray-bias-v1.json").read_bytes())
    trays = export["trays"]
    assert export["matches_web_400"]
    assert sum(x>0 for t in trays for x in t["exact_center_gaps_um"]) == 32
    for i, expected in enumerate([30,25,21,5]):
        assert sum(t["sweeps"][i]["worst_clear"] for t in trays) == expected
        assert all(t["sweeps"][i]["guaranteed_clear"] <= t["sweeps"][i]["worst_clear"] for t in trays)
