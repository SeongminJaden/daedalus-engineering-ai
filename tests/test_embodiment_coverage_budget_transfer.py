from copy import deepcopy

import pytest

from projects.manipulator import embodiment_coverage_budget_transfer as study


def test_horizon_caps_and_abstentions():
    default = study.audit(study.DEFAULT_CAPS)
    assert default["decision"]["body"]["selected"] == study.SECTIONS[0]
    clip,bore = [default["evaluation"][family] for family in study.TRANSFER]
    assert [m["result"] for m in clip["marks"]] == ["feasible","policy_abstained"]
    assert bore["physically_observed"] == 0 and bore["complete"] is False
    assert all(m["physical_pass"] is None and m["margins"]["stress_pa"] is None for m in bore["marks"])
    first = study.audit(study.DEFAULT_CAPS,1)["decision"]["body"]
    assert first["selected"] == study.SECTIONS[1]
    assert study.audit(dict(study.DEFAULT_CAPS,stress_pa=90000.),1)["decision"]["body"]["selected"] == study.SECTIONS[0]
    tight = study.audit(dict(study.DEFAULT_CAPS,requested_nm=3.59))
    assert tight["decision"]["body"]["selected"] is None
    assert all(v["complete"] is None and v["marks"] is None for v in tight["evaluation"].values())


def test_evaluation_cannot_change_choice(monkeypatch):
    data = study.read_verified()
    original = study.audit(study.DEFAULT_CAPS)
    changed = deepcopy(data)
    for row in changed["rows"]:
        if row["family"] in study.TRANSFER and row["metrics"]:
            row["metrics"]["stress_pa"] *= 10
    monkeypatch.setattr(study,"read_verified",lambda path:changed)
    res = study.audit(study.DEFAULT_CAPS)
    assert res["decision"] == original["decision"]
    assert res["evaluation"] != original["evaluation"]
    with pytest.raises(ValueError,match="mixed-family"):
        study.select(changed["rows"],data["designs"],study.DEFAULT_CAPS,2,{})


def test_inclusive_limit_provenance_and_invalid_inputs(tmp_path):
    d = study.read_verified()
    row = d["rows"][0]
    m = d["designs"][row["section"]]["identity"]["mass_kg"]
    exact = dict(mass_kg=m,requested_nm=row["metrics"]["requested_nm"],stress_pa=row["metrics"]["stress_pa"])
    assert study.assess(row,m,exact)["result"] == "feasible"
    with pytest.raises(ValueError,match="trace"):
        study.assess(dict(row,trace_sha256=None),m,exact)
    with pytest.raises(ValueError,match="positive"):
        study.select([],{},dict(study.DEFAULT_CAPS,stress_pa=float("nan")),2,{})
    bad = tmp_path/"changed.json"
    bad.write_bytes(study.SOURCE.read_bytes()+b" ")
    with pytest.raises(ValueError,match="Changed paired"):
        study.read_verified(bad)
