import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_pair_choice_transfer as study


def test_split_access_and_reproducibility(monkeypatch):
    real=study.load
    def train(name):
        assert name in (study.DEV,study.MASS)
        return real(name)
    monkeypatch.setattr(study,"load",train)
    seal=study.freeze()
    def test(name):
        assert name==study.EVAL
        return real(name)
    monkeypatch.setattr(study,"load",test)
    outcome=study.evaluate(seal)
    data=dict(schema="daedalus.spacer_pair_choice_transfer.v1",development=seal,evaluation=outcome)
    assert (json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_failed_transfer_and_unknown_physics():
    d=study.audit()
    r=d["evaluation"]["results"]["stress_reserve"]
    assert r["choice"]=="3.9" and r["status"]=="failed" and r["oracle"]["choice"]=="4.0"
    assert r["mass_regret_kg"] is r["time_difference_s"] is None
    assert r["oracle"]["scores"]["3.9"]["observed_margins"]["stress_pa"]==pytest.approx(-434.925821)
    designs=copy.deepcopy(d["evaluation"]["designs"])
    del designs["4.0"]["rows"]["exit"]
    contrast=study.paired.choose(designs,study.CAPS["stress_reserve"],study.REQUIRED)
    assert contrast["choice"] is None and contrast["scores"]["4.0"]["status"]=="unknown"
    assert d["evaluation"]["results"]["registered"]["mass_regret_kg"]==0


def test_reject_tampered_decision_and_release(monkeypatch):
    seal=study.freeze()
    bad=copy.deepcopy(seal)
    bad["body"]["choices"]["stress_reserve"]["choice"]="4.0"
    with pytest.raises(ValueError,match="seal"):
        study.evaluate(bad)
    report=study.load(study.EVAL)
    report["outcomes"]["3.9"]["release"]["q_rad"][1]+=.001
    monkeypatch.setattr(study,"load",lambda _:report)
    with pytest.raises(ValueError,match="release"):
        study.evaluate(seal)
