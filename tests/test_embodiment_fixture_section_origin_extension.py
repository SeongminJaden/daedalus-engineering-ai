import json
import pytest

from projects.manipulator import embodiment_fixture_section_origin_extension as s


def test_protocols_change_only_origin_within_each_plant(monkeypatch):
    monkeypatch.setattr(s,"replay",lambda indicated,*,actual:(actual,indicated))
    assert [s.simulate(c) for c in s.CELLS]==[(5.90,5.92),(6.10,6.10)]
    with pytest.raises(ValueError,match="plant differs"):
        s.compare({"dimensions_mm":[80,100,6.1]},{"dimensions_mm":[80,100,5.9]})


def test_two_new_cells_and_frozen_support():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-origin-extension-v1.json").read_bytes())
    source=s.ref.frozen("embodiment-fixture-section-wall-pair-v1.json",s.SOURCE)
    assert [(c["actual_mm"],c["indicated_mm"]) for c in data["cases"]]==list(s.CELLS)
    assert data["zero_metrics_displacement_support_nm_rad"]==1_805_602.5
    assert data["half_metrics_displacement_support_nm_rad"]==1_800_000.
    for c in data["cases"]:
        assert c["half"] in source["cases"]
        for phase in ("zero","half"):
            lo,hi=c[phase]["stiffness_interval_nm_rad"]
            assert c["ratings"][phase]["passes"]==(lo<=s.EFFECTIVE and (hi is None or s.NOMINAL<=hi))
        r=c["zero"]["metrics"]
        assert r["sample_count"]==768 and r["status"]=="completed"
        assert r["displacement_passes"]==(r["peaks"]["displacement_m"]["displacement_m"]<=data["budget_m"])
