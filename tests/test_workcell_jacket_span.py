import json

import pytest

from scripts import workcell_jacket_span as s


def test_maximal_groups_by_endpoint_sweep():
    d = json.loads((s.DATA/"workcell-jacket-span-v1.json").read_bytes())
    for key in ("source","export"):
        for row in d[key]["rows"]:
            for label in ("subset","full"):
                result = row[label]
                bounds = {i:row["gaps"][i]["shift_limits_mm"] for i in result["indices"]}
                groups = {tuple(i for i,(lo,hi) in bounds.items() if lo+1.3<=shift<=hi-1.3)
                          for shift in (a+1.3 for a,_ in bounds.values())}
                largest = max(map(len,groups))
                assert sorted(g for g in groups if len(g)==largest)==list(map(tuple,result["largest_feasible_sets"]))
                assert result==s.select(row["gaps"],result["indices"])
                assert result["clearance_mm"]==pytest.approx((result["width_mm"]-2.60)/2)


def test_only_full_array_over_long_span_fails():
    d = json.loads((s.DATA/"workcell-jacket-span-v1.json").read_bytes())
    for key in ("source","export"):
        short,long = d[key]["rows"]
        assert short["full"]["clearance_mm"]>0 and short["subset"]["clearance_mm"]>0
        assert long["subset"]["clearance_mm"]>0
        assert (long["full"]["clearance_mm"]<0)==(key=="export")
    assert d["export"]["rows"][1]["full"]["conflicts"]==[[0,4],[1,4],[1,5]]
