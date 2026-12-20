from itertools import product
import json

import pytest

from scripts.workcell_jacket_localization import ROOT, reachable, study


def test_cutoff_and_shared_center():
    assert reachable([9],2.25)=={(1,),(2,)}
    assert reachable([18],2.25)=={(2,)}
    assert reachable([9,9],2.26)=={(1,1),(1,2),(2,1)}
    with pytest.raises(ValueError):
        reachable([9],4.5)


def test_small_discrete_oracle():
    for gaps in product((9,18),repeat=3):
        for radius in (2.,2.25,2.5):
            # Three successive strict inequalities may require steps below 0.25 mm.
            values = [i/8 for i in range(-int(8*radius),int(8*radius)+1)]
            states = {((),x) for x in values}
            for d in gaps:
                states = {(prefix+(1 if d+y-x<13.5 else 2,),y)
                          for prefix,x in states for y in values}
            assert reachable(gaps,radius)=={word for word,_ in states}


def test_frozen_and_bounded_coverage():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-localization-v1.json").read_bytes())
    for row in report["cases"]:
        assert row["bounded"]["can_mislabel"]==0
        assert row["bounded"]["always_correct"]+row["bounded"]["can_abstain"]==row["views"]
        if row["radius_mm"]<=2.24:
            assert row["bounded"]["always_correct"]==row["frozen"]["always_correct"]==row["views"]
        if row["radius_mm"]==2.26 and row["width"]==4:
            assert row["frozen"]["can_mislabel"]==36
            assert row["bounded"]["always_correct"]==4
