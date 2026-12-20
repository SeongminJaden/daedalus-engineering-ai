import json

import pytest

from scripts import workcell_jacket_pitch_split as s


def test_split_excludes_test_extremes_and_duplicate_planes():
    a = dict(x_mm=100,residual_mm=[.1]*4)
    b = dict(x_mm=105,residual_mm=[.1,.1,.1,.2])
    result = s.evaluate([a],[b])
    assert result["limit_mm"]==.1
    assert result["misses"]==[dict(x_mm=105,first_cable=3,excess_mm=.1)]
    for left,right in (([a],[a]),([a,a],[b]),([],[a])):
        with pytest.raises(ValueError):
            s.evaluate(left,right)


def test_archived_alternating_and_midpoint_sections():
    data = json.loads((s.DATA/"workcell-jacket-pitch-split-v1.json").read_bytes())
    old = json.loads((s.DATA/"workcell-jacket-pitch-v1.json").read_bytes())
    for k in ("source","export"):
        r = data[k]
        assert old[k]["sha256"]==r["sha256"]
        rows = old[k]["sections"]
        mid = [dict(x_mm=x,residual_mm=v) for x,*v in r["midpoint_residuals_mm"]]
        assert [a["x_mm"] for a in mid]==[x+2.5 for x in range(100,1050,5)]
        assert r["even_to_odd"]==s.evaluate(rows[::2],rows[1::2])
        assert r["odd_to_even"]==s.evaluate(rows[1::2],rows[::2])
        assert r["even_to_mid"]==s.evaluate(rows[::2],mid)
        assert r["full_to_mid"]==s.evaluate(rows,mid)
        assert r["midpoint_max_mm"]==max(max(a["residual_mm"]) for a in mid)
    assert [m["x_mm"] for m in data["export"]["even_to_odd"]["misses"]]==[345,645]
