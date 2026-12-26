import json

import pytest

from projects.manipulator import embodiment_payload_decision_receipt as s


def test_reproduction_registered_choices_and_witness():
    d=s.receipt()
    assert s.dataset.encoded(d).encode()==s.ARCHIVE.read_bytes()
    assert s.dataset.digest(d["receipt"])==d["receipt_sha256"]
    entries=d["receipt"]["entries"]
    assert {k:v["selected"] for k,v in entries.items()}==dict(
        registered="3.5",mass_reserve="3.5",stress_reserve="4.0",torque_reserve=None,
        tracking_reserve=None,mass_plus_stress=None)
    view=s.dataset.read(s.dataset.ARCHIVE,"design_selection")
    r=entries["stress_reserve"]["gauges"]["3.5"]
    witness=view["marks"][r["witness_ids"]["stress_pa"]]
    assert 95000.-witness["metrics"]["stress_pa"]==r["margins"]["stress_pa"]<0
    assert set(s.receipt(names=["stress_reserve"])["receipt"]["entries"])=={"stress_reserve"}


def test_missing_scenario_and_split_leakage():
    view=s.dataset.read(s.dataset.ARCHIVE,"design_selection")
    caps=view["contexts"]["registered"]["caps"]
    key=next(k for k,g in view["groups"].items() if g["payload_g"]==150 and g["wall_mm"]=="3.5")
    for mid in view["groups"].pop(key)["mark_ids"]:
        view["marks"].pop(mid)
    r=s.scores(view,caps)["3.5"]
    assert r["status"]=="unassessed" and r["observed_marks"]==3 and len(r["missing"])==3
    ev=s.dataset.read(s.dataset.ARCHIVE,"transfer_evaluation")
    with pytest.raises(ValueError,match="protocol"):
        s.scores(ev,caps)
    view["groups"].update(ev["groups"])
    with pytest.raises(ValueError,match="split"):
        s.scores(view,caps)


def test_modified_input_and_unknown_context(tmp_path):
    data=json.loads(s.dataset.ARCHIVE.read_bytes())
    data["contexts"]["registered"]["caps"]["mass_kg"]=100.
    p=tmp_path/"modified.json"
    p.write_text(s.dataset.encoded(data))
    with pytest.raises(ValueError,match="hash"):
        s.receipt(p)
    with pytest.raises(ValueError,match="registered"):
        s.receipt(names=["arbitrary"])
