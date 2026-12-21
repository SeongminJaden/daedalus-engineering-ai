import json
import pytest

from scripts.workcell_ring_center import ROOT
from scripts.workcell_sidecar_transfer import study
from scripts.workcell_edge_direction import inputs, observations


def test_transfer_without_refitting():
    data = study()
    assert data == json.loads((ROOT/"workcell-sidecar-transfer-400.json").read_bytes())
    assert [r["scores"]["step_7"]["disagreements"] for r in data["rows"]] == [0,0,224,233]
    assert [r["scores"]["export"]["contacts"] for r in data["rows"]] == [0,0,97,54]
    for row in data["rows"]:
        scores = row["scores"]
        assert scores["step_1"] == scores["source"]
        assert scores["source"]["rigid"] == 24576-4*len(row["withheld_before_registration"])
        assert scores["step_1"]["slip"] == scores["step_7"]["slip"] == 0
        assert min(row["source_margins_um"].values()) > 2**-.5


def test_marker_rejection_requires_explicit_accounting():
    _,source,names,arms,bias = inputs()
    shift = 20*complex(.25881904510252,.96592582628907)
    with pytest.raises(ValueError, match="Marker decisions"):
        list(observations(2048,shift,source,names,arms,bias))
    rejected = []
    rows = list(observations(2048,shift,source,names,arms,bias,withheld=rejected))
    assert rejected == [[.21875,-.34375]]
    assert len(rows) == 8 and all(len(hits)==255 for _,_,_,hits in rows)
