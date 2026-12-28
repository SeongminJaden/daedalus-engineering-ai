from decimal import Decimal

import pytest

from projects.manipulator import embodiment_annular_spring_tare as study


@pytest.mark.parametrize("p,counts,bounds", [
    (".304",{30,31},[-.004,.006]),(".336",{33,34},[-.006,.004])])
def test_threshold_partition_matches_independent_dense_grid(p,counts,bounds):
    preload=Decimal(p)
    rows=study.partition(preload)
    observed={r["counts"] for r in rows}
    grid={study.observe(preload,Decimal(i)/100000)["counts"] for i in range(-2000,2001)}
    assert observed==grid==counts
    assert [float(study.STEP*c-preload) for c in (min(counts),max(counts))]==bounds
    integer=[study.observe(preload,study.STEP*i)["counts"] for i in (-2,0,2)]
    assert len(set(integer))==1


def test_separately_rounded_half_count_ties_cannot_be_discarded():
    row=study.observe(Decimal(".300"),Decimal("-.005"))
    assert (row["loaded_counts"],row["tare_counts"],row["counts"])==(30,-1,31)
    assert {r["counts"] for r in study.partition(Decimal(".300"))}=={30,31}


def test_match_requires_both_plant_factors_and_controller_count():
    row=dict(factors=[.95,1.05],reading_counts=30)
    assert study.matched([row],(.95,1.05),30)==row
    assert study.matched([row],(1.05,.95),30) is None
    assert study.matched([row],(.95,1.05),31) is None
    with pytest.raises(ValueError,match="Ambiguous"):
        study.matched([row,row],(.95,1.05),30)
