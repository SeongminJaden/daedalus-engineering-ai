import json

import numpy as np
import pytest

from scripts.workcell_edge_pair import ROOT, decide, study


def test_wrap_and_opposed_edges():
    edge = dict(edge_turn_urad=(np.pi-.01)*1e6, signed_errors_urad=[1e4,-3e6], length_um=1e5)
    opposite = dict(edge,edge_turn_urad=(-np.pi+.01)*1e6)
    assert decide([edge,opposite],0,0)["paired"] == 0
    with pytest.raises(ValueError, match="Opposed"):
        decide([edge,dict(edge,edge_turn_urad=-1e4)],0,0)


def test_source_edges_and_equal_zero_noise():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert len(report["rows"]) == 56
    for g,edges in report["observations"].items():
        assert all(max(e["association_um"]) == 0 for e in edges)
        assert decide(edges,0,0)["paired"] == decide(edges,1,0)["paired"]
    assert all(row[k]["clear"]==5 for row in report["rows"] for k in ("single","paired"))


def test_archive_switch_and_limit():
    report = json.loads((ROOT/"workcell-edge-pair-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-edge-rule-v1.json").read_bytes())
    assert report["visual_sha256"] == old["visual_sha256"]
    changed = []
    for r in report["rows"]:
        if r["edge"]==0 and r["endpoint_um"]==0:
            assert r["single"]["choice"] == old["decisions"]["visual"][r["tray"]]["choice"]
        if r["single"]!=r["paired"]:
            changed.append((r["tray"],r["edge"],r["endpoint_um"]))
            assert r["single"]["minimum_um"] < .3 < 2 < r["paired"]["minimum_um"]
        if r["tray"]=="3" and r["endpoint_um"]==-5:
            assert r["paired"]["minimum_um"] < .3
    assert changed == [("3",0,-1.),("3",0,-2.)]
