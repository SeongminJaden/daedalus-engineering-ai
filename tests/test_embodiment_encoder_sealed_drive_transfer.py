from copy import deepcopy
import pytest
from projects.manipulator import embodiment_encoder_sealed_drive_transfer as study


def test_boundaries_read_order_and_outcome_leakage(monkeypatch):
    calls=[]
    orig_read,orig_seal=study.fmt.read,study.seal
    def track_read(root,n,h):
        calls.append(n)
        return orig_read(root,n,h)
    def track_seal(dev,cap):
        calls.append("seal")
        return orig_seal(dev,cap)
    monkeypatch.setattr(study.fmt,"read",track_read)
    monkeypatch.setattr(study,"seal",track_seal)
    a=study.report()
    assert calls[:5]==[study.panel.PINS[k][0] for k in study.DRIVES]+["seal","seal",study.PANEL[0]]
    assert [s["status"] for s in a["scores"]]==["passed","abstained_on_encoder"]
    assert all(s["comparators"]["ak80"]["status"]=="unknown" for s in a["scores"])
    d=orig_read(study.fmt.ROOT,*study.PANEL)["dataset"]
    rows={r["drive"]:deepcopy(r) for r in d["rows"] if r["task"]=="drain"}
    rows["ak70"]["metrics"]["torque_nm"]=4.
    changed=study.score(a["decisions"][0],rows)
    assert changed["status"]=="failed" and changed["decision_sha256"]==a["scores"][0]["decision_sha256"]


def test_no_choice_for_missing_or_failed_evidence():
    dev=study.development(study.fmt.ROOT)
    del dev["rows"]["ak70"]
    d=study.seal(dev,3.7)["body"]
    assert d["choice"] is None and d["cases"]["ak70"]["status"]=="unknown"
    dev["rows"]["ak80"]["task"]="drain"
    with pytest.raises(ValueError,match="encoder evidence"):
        study.seal(dev,3.7)
