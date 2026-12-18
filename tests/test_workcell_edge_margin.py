import json

import numpy as np
import pytest

from scripts.workcell_edge_margin import ROOT, probe, study


def test_known_bisector_and_equal_rotations():
    nominal = np.indices((3,3)).reshape(2,-1).T.astype(float)
    edge = np.array([[0.,0.],[2.,0.]])
    assert probe(nominal,nominal,edge,edge)["endpoint_um"] is None
    observed = nominal.copy()
    observed[[0,8]] = nominal[[2,6]]
    result = probe(nominal,observed,edge,edge)
    assert result["endpoint_um"] == pytest.approx(1e6)
    assert [r["choice"] for r in result["trials"]] == [1,1,1,0]


def test_source_trials():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    d = study(raw,candidate=True)
    assert not d["matches_web_400"]
    for r in d["decisions"].values():
        for t in r["trials"]:
            assert (t["choice"] != r["choice"]) == (t["mode"]=="opposing" and t["factor"]>1)


def test_export_count_masks_margin_loss():
    d = json.loads((ROOT/"workcell-edge-margin-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-edge-rule-v1.json").read_bytes())
    assert d["visual_sha256"] == old["visual_sha256"]
    for key,r in d["decisions"].items():
        assert r["choice"] == old["decisions"]["visual"][key]["choice"]
        assert [t["choice"] for t in r["trials"]] == [r["choice"]]*3+[1-r["choice"]]
    assert d["smallest_margin_tray"] == "3"
    assert d["decisions"]["3"]["endpoint_um"] == pytest.approx(.7328,abs=.0001)
    c = d["cases"][1]
    assert c["limit_um"] == 5 and c["original"] == c["switched"] == 20
    assert c["tray_minimum_um"] > 2 and 0 < c["alternate_minimum_um"] < .3
