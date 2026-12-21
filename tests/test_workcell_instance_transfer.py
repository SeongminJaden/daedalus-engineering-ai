import json
import numpy as np
from scripts import workcell_instance_transfer as transfer


def test_mutually_exclusive_outcomes():
    z = np.array([[0.,0.,0.,0.,0.,0.]])
    owner = np.array([["pin"]*5+["bench"]])
    depth = np.array([[.0005,0.,.001,.001,-np.inf,-np.inf]])
    names = transfer.normalize(np.array([["pin_2","rail_1","pin","rail","",""]]))
    result = transfer.compare((z,owner),(depth,names),np.array(["pin"]))
    assert result == dict(excluded=1,miss=1,both_pass=1,owner_only_failure=1,
                          depth_only_failure=1,both_fail=1)


def test_family_and_phase_totals():
    root = transfer.pixels.labels.ROOT
    data = json.loads((root/"workcell-instance-transfer-v1.json").read_text())
    parent = transfer.pixels.archive("workcell-instance-pixels-v1.json",transfer.PARENT)
    for c,p in zip(data["cases"],parent["cases"],strict=True):
        assert c["width_px"] == p["width_px"]
        assert c["shared"]["both_pass"]+p["wrong_hits"]==c["queries"]
        assert sum(c["export"].values())==sum(c["shared"].values())==c["queries"]
        assert c["export"]["excluded"]==p["wrong_hits"]
        for key,n in c["export"].items():
            assert sum(g[key] for g in c["export_by_family"].values())==n
        assert len(c["depth_witnesses"])==c["export"]["depth_only_failure"]
        for w in c["depth_witnesses"]:
            assert abs(w["signed_mm"])>.5 and 0<=w["phase"]<64 and 0<=w["patch"]<9
