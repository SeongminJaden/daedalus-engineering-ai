import json
from itertools import product

import pytest

from projects.manipulator import embodiment_wall_profile_factorial as s


def test_two_missing_assignments_only(monkeypatch):
    def capture(n,**kwargs):
        return kwargs
    monkeypatch.setattr(s.pair.bias.prior.pilot,"simulate",capture)
    for name in s.NEW:
        case=s.replay((name,[.4,.6,.9,1.]))
        assert case["estimator_matches_physical"] and case["wall_mm"]==5.94 and case["indicated_mm"]==5.92
        assert case["predictor_matches_physical"]==(name=="predictor_estimator")
        assert case["torque_matches_physical"]==(name=="torque_estimator")
    with pytest.raises(ValueError):
        s.replay(("matched",[1.]))


def test_changed_prefix_rejected_incomplete_prefix_unverified():
    names=[n for pair in s.PAIRS for n in pair]
    runs={n:dict(prefix_count=98,prefix_sha256="one") for n in names}
    cells={n:dict(passed=False,fit_mass_kg=None,tracking_margin_m=None,effective_margin_nm_rad=None) for n in names}
    runs["matched"]["prefix_sha256"]="two"
    with pytest.raises(ValueError,match="pre-update history"):
        s.compare_histories(runs,cells)
    runs["matched"]["prefix_count"]=3
    assert s.compare_histories(runs,cells)[-1]["prefix_matches"] is None


def test_archive_full_factorial_and_effects():
    ref=s.pair.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-factorial-v1.json").read_bytes())
    old=ref.frozen("embodiment-wall-profile-pair-v1.json",s.PAIR_SHA)
    assert {tuple(x[k] for k in ("predictor","torque","estimator")) for x in d["model_walls_mm"].values()}==set(product((5.92,5.94),repeat=3))
    for row,o in zip(d["cases"],old["cases"],strict=True):
        assert len(row["comparison"])==8 and row["fractions"]==o["fractions"]
        assert {k:v for k,v in row["comparison"].items() if k not in s.NEW}==o["comparison"]
        assert len(row["estimator_effects"])==4
        for e in row["estimator_effects"]:
            assert e["prefix_matches"]
            a,b=(row["comparison"][e[k]] for k in ("before","after"))
            assert e["fit_mass_change_kg"]==b["fit_mass_kg"]-a["fit_mass_kg"]
            assert e["effective_margin_change_nm_rad"]==b["effective_margin_nm_rad"]-a["effective_margin_nm_rad"]
