import json
import pytest
from projects.manipulator import embodiment_arch_probe_gauge_frontier as model


def test_threshold_equality_missing_and_invalid():
    worst = dict(peak_von_mises_pa=3.,tcp_displacement_m=1.)
    assert model.admissible(worst,3.,1.) is True
    assert model.admissible(worst,2.99,None) is False
    assert model.admissible(worst,None,1.) is None
    with pytest.raises(ValueError):
        model.admissible(worst,float("nan"),1.)


def test_reproduction_controls_and_observed_mass_demand_tradeoff(monkeypatch):
    monkeypatch.setattr(model.prior.support.clone,"infer",lambda *_: pytest.fail("Unexpected inference"))
    doc = model.study(40000.,.65e-6)
    root = model.prior.support.grid.fixed.bc.ROOT
    assert (root/"embodiment-arch-probe-gauge-frontier-v1.json").read_bytes() == (
        json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    assert len(doc["rows"]) == 12
    for row in doc["rows"]:
        candidates = row["candidates"]
        assert [c["wall_mm"] for c in candidates] == list(model.GAUGES_MM)
        assert row["least_tested_eligible_wall_mm"] == min(c["wall_mm"] for c in candidates if c["eligible"])
        for a,b in zip(candidates,candidates[1:]):
            assert a["forearm_mass_kg"] < b["forearm_mass_kg"]
            assert all(a["worst"][k] > b["worst"][k] for k in model.METRICS)
        for c in candidates:
            assert all(s["zero"][k] == 0 for s in c["states"].values() for k in model.METRICS)
