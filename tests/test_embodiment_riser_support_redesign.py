from fractions import Fraction
import json

from projects.manipulator import embodiment_riser_support_redesign as model


def test_witness_and_upper_bound_have_different_verdicts():
    limits=dict(loss_fraction=.1,required_margin_nm_rad=1)
    row=dict(lower_nm_rad=8.,upper_nm_rad=10.,upper_is_witness=True)
    assert model.classify(row,10.,limits)=="verified"
    assert model.classify(row,11.,limits)=="unassessed_above_witness"
    assert model.classify({**row,"upper_is_witness":False},11.,limits)=="exceeds_upper_bound"
    assert model.classify({**row,"upper_nm_rad":None},11.,limits)=="unassessed"


def test_frozen_roster_and_direct_boundaries():
    d=model.study()
    assert d==json.loads((model.evidence.ref.ROOT/"embodiment-riser-support-redesign-v1.json").read_bytes())
    assert len(d["rows"])==24 and all(r["frozen_status"]=="fail" for r in d["rows"])
    assert all(r["upper_nm_rad"] is None and not r["upper_is_witness"] for r in d["rows"])
    t=d["minimum_riser_rating"]
    n=Fraction(t["minimum_nominal_nm_rad"])
    prev=Fraction(t["preceding_replay"]["rating_nm_rad"])
    lower=max(Fraction(r["lower_nm_rad"]) for r in d["rows"])
    assert prev*9/10 < lower+36500 <= n*9/10
    assert t["preceding_replay"]["insufficient"]==t["binding_cases"]
    assert d["feasible_with_frozen_rating_as_cap"] is False
    assert d["frozen_panel_rating_on_risers"]["counts"]=={"insufficient_lower_margin":24}
    assert d["minimum_panel_rating_on_risers"]["counts"]=={"insufficient_lower_margin":24}
    alternative=d["alternative_whole_unit_rating"]
    assert alternative["counts"]=={"verified":24}
    assert Fraction(alternative["nominal_nm_rad"]-1)*9/10 < lower+36500
