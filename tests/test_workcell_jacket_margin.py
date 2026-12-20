from itertools import product
import json

import pytest

from scripts import workcell_jacket_margin as s


def test_exact_optimum_against_exhaustive_assignments():
    intervals = [(0,4),(1,6),(4,9),(7,11),(8,13)]
    for cap in range(1,5):
        def margin(labels):
            return min((min(b for (_,b),k in zip(intervals,labels) if k==i)-
                        max(a for (a,_),k in zip(intervals,labels) if k==i))/2 for i in set(labels))
        best = max(map(margin,product(range(cap),repeat=len(intervals))))
        assert s.optimize(intervals,cap)["margin_mm"]==(best if best>=0 else None)
    assert s.optimize([(0,1),(1,2)],1)["margin_mm"]==0


def test_optimal_commands_at_both_error_extremes():
    prior = json.loads((s.DATA/"workcell-jacket-commands-v1.json").read_bytes())
    data = s.study()
    assert data==json.loads((s.DATA/"workcell-jacket-margin-v1.json").read_bytes())
    for key in ("source","export"):
        fine = prior[key]["fine_intervals_mm"]
        for row in data[key]:
            step = len(fine)//row["bin_count"]
            for design in row["designs"]:
                commands = design["commands"]
                if commands is None:
                    assert (key,row["bin_count"],design["cap"])==("export",64,8)
                    continue
                assert len(commands)<=design["cap"]
                assert sorted(i for c in commands for i in c["bins"])==list(range(row["bin_count"]))
                margins = [min(c["shift_mm"]-a,b-c["shift_mm"]) for c in commands for i in c["bins"]
                           for a,b in fine[i*step:(i+1)*step]]
                assert min(margins)==pytest.approx(design["margin_mm"],abs=1e-12)
