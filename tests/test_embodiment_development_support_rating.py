from fractions import Fraction
import json

from projects.manipulator import embodiment_development_support_rating as model


def test_complete_archive_matches_all_primary_intervals_and_midpoint():
    d=model.study()
    assert d==json.loads((model.evidence.ref.ROOT/"embodiment-development-support-rating-v1.json").read_bytes())
    assert len(d["rows"])==d["all_conditions"]["conditions"]==24
    assert d["midpoint"]["conditions"]==8
    for name in ("all_conditions","midpoint"):
        group=d[name]
        rows=[r for r in d["rows"] if name=="all_conditions" or r["condition"]["wall_mm"]==5.96]
        for sub in ("threshold_replay","preceding_replay","installed_replay"):
            witness=group[sub]
            k=Fraction(witness["rating_nm_rad"])
            margin=min(k*9/10-Fraction(r["lower_nm_rad"])-36500 for r in rows)
            assert witness["passes"] == (margin>=0)
            assert Fraction(witness["worst_effective_margin_after_reserve_nm_rad"])<=margin
        assert group["minimum_nominal_nm_rad"]==max(r["archived_minimum_nominal_nm_rad"] for r in rows)
        assert group["binding_cases"]==group["preceding_replay"]["insufficient"]
        assert not group["preceding_replay"]["passes"] and group["threshold_replay"]["passes"]


def test_finite_upper_applies_at_nominal_and_governing_ties_survive():
    limits=dict(loss_fraction=.1,required_margin_nm_rad=1,nominal_nm_rad=11.)
    rows=[dict(condition=name,lower_nm_rad=8.,upper_nm_rad=10.) for name in ("a","b")]
    result=model.size(rows,limits)
    assert result["minimum_nominal_nm_rad"]==10. and result["binding_cases"]==["a","b"]
    assert result["installed_replay"]["above_upper"]==["a","b"]
    rows[0]["upper_nm_rad"]=9.5
    assert model.size(rows,limits)["minimum_nominal_nm_rad"] is None
