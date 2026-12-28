import math
from decimal import Decimal as D

import pytest

from projects.manipulator import embodiment_annular_tare_drift as study


def enumerate_counts(drift):
    p,s=D(".336"),D(".005")
    cuts={D("-.02"),D(".02")}
    for i in range(-8,80):
        tie=(D(i)+D(".5"))*s
        for b in (tie,tie-p-drift):
            if min(cuts)<=b<=max(cuts):
                cuts.add(b)
    ordered=sorted(cuts)
    witnesses=cuts|{(a+b)/2 for a,b in zip(ordered,ordered[1:])}
    def q(v):
        return (1 if v>=0 else -1)*math.floor(abs(v/s)+D(".5"))
    return {q(p+b+drift)-q(b) for b in witnesses}


@pytest.mark.parametrize("drift,covered", [
    ("-.00100001",False),("-.001",True),("-.00099999",True),("0",True),
    (".00399999",True),(".004",False),(".00400001",False)])
def test_independent_tie_and_open_cell_enumeration(drift,covered):
    d=D(drift)
    assert (enumerate_counts(d)<={67,68})==covered
    interval,_=study.drift_interval(D(".336"),[D("-.02"),D(".02")],[67,68])
    assert interval==dict(lower=D("-.001"),lower_inclusive=True,upper=D(".004"),upper_inclusive=False)


def test_fixed_zero_tare_and_stop_on_invalid_count_set():
    span,_=study.drift_interval(D(0),[D(0),D(0)],[0])
    assert span==dict(lower=D("-.0025"),upper=D(".0025"),lower_inclusive=False,upper_inclusive=False)
    with pytest.raises(ValueError):
        study.drift_interval(D(0),[D(0),D(0)],[1,3])


def test_counterexamples_preserve_distinct_evidence_status():
    witnesses=study.report()["boundary_witnesses"]
    assert witnesses[0]["estimate_nm"]==D(".330")
    assert witnesses[0]["evidence"]=="observed_two_knot_failure"
    assert witnesses[4]["estimate_nm"]==D(".345")
    assert witnesses[4]["evidence"]=="unassessed"
