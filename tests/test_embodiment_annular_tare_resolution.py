from decimal import Decimal

import pytest

from projects.manipulator import embodiment_annular_tare_resolution as study


@pytest.mark.parametrize("step,expected", [(".010",{"0.330","0.340"}),(".005",{"0.335","0.340"}),(".002",{"0.336","0.338"})])
def test_signed_ties_and_open_cells_exhaust_bias_interval(step,expected):
    p=Decimal(".336")
    s=Decimal(step)
    cells=study.partition(p,s)
    assert {r["estimate_nm"] for r in cells}==expected
    for i in range(-200,201):
        bias=Decimal(i)/10000
        hits=[r for r in cells if (Decimal(r["bias_nm"])==bias if r["kind"]=="boundary" else
                                   Decimal(r["bounds_nm"][0])<bias<Decimal(r["bounds_nm"][1]))]
        assert len(hits)==1
        assert hits[0]["difference"]==study.counts(p,bias,s)["difference"]


def test_submillitorque_tie_discontinuity_is_not_dropped():
    cells=study.partition(Decimal(".336"),Decimal(".002"))
    assert all(r["estimate_nm"]=="0.336" for r in cells if r["kind"]=="open_interval")
    tie=study.counts(Decimal(".336"),Decimal("-.001"),Decimal(".002"))
    assert tie==dict(unloaded=-1,loaded=168,difference=169,estimate_nm="0.338")
    with pytest.raises(ValueError):
        study.partition(Decimal(".336"),Decimal("0"))
