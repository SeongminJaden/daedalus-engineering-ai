from copy import deepcopy
import pytest
from projects.manipulator import embodiment_fixture_routed_reset_transfer as study


def test_fixed_vs_routed_transfer():
    d = study.report()
    c = d["contexts"]["combined_reserve"]
    assert c["receipt"]["body"]["routed"]=={"indicator":"3.66","relay":"3.60"}
    assert c["scores"]["routed"]["eligible"]==2
    assert c["scores"]["fixed"]["eligible"]==0
    assert all(row["outcome"]=="abstained" for row in c["scores"]["fixed"]["fixtures"].values())


def test_frozen_selection_censoring_and_release_leakage():
    d = study.archive.read(study.archive.ROOT,study.SOURCE)
    decision = d["scenarios"]["combined_reserve"]["four_cell_decision"]
    original,yaw = [study.partition(decision,s) for s in ("original","yaw")]
    receipt = study.seal(original,d["identity"],decision["caps"])
    target = deepcopy(yaw)
    target["3.66"]["indicator"]=None
    s = study.score(receipt,original,target)
    assert s["routed"]["fixtures"]["indicator"]["outcome"]=="unknown"
    assert s["routed"]["denominator"]==2
    target["3.66"]["relay"]["release_sha256"]=original["3.66"]["indicator"]["release_sha256"]
    with pytest.raises(ValueError,match="share"):
        study.score(receipt,original,target)
    receipt["body"]["routed"]["indicator"]="3.60"
    with pytest.raises(ValueError,match="Changed"):
        study.score(receipt,original,yaw)
