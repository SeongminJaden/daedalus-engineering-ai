import json

import pytest

from scripts import workcell_jacket_width as s


def test_width_cost_is_twice_execution_error():
    fine = [(0,.2),(.1,.3)]
    for cap in (1,2):
        a,b = [s.size(fine,2,cap,e) for e in (0,.01)]
        assert a["limiting_width_mm"]-b["limiting_width_mm"]==pytest.approx(.02)
    with pytest.raises(ValueError):
        s.size(fine,3,1)


def test_both_error_extremes_against_original_intervals():
    data = json.loads((s.DATA/"workcell-jacket-width-v1.json").read_bytes())
    old = json.loads((s.DATA/"workcell-jacket-commands-v1.json").read_bytes())
    for k in ("source","export"):
        fine = old[k]["fine_intervals_mm"]
        for row in data[k]:
            count = row["bin_count"]
            step = len(fine)//count
            assert len(row["commands"])<=row["command_cap"]
            assert sorted(i for c in row["commands"] for i in c["bins"])==list(range(count))
            limits = []
            for c in row["commands"]:
                for i in c["bins"]:
                    for a,b in fine[i*step:(i+1)*step]:
                        for dz in (-.010,.010):
                            z = c["shift_mm"]+dz
                            limits.append(s.WIDTH+2*min(z-a,b-z))
            assert min(limits)==pytest.approx(row["limiting_width_mm"],abs=1e-12)
    assert data["export"][0]["limiting_width_mm"]<2.55<data["source"][0]["limiting_width_mm"]
    assert data["export"][-1]["limiting_width_mm"]>2.58
