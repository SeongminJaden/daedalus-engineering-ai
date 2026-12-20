import json

import pytest

from scripts import workcell_jacket_alignment_error as s


def test_shared_shift_over_union_and_invalid_length():
    def limit(a,b):
        return 3-.1*(b-a)
    result = s.evaluate(limit,100,3.5)
    assert result["bands"]==[dict(min_error_mm=-1.,max_error_mm=1.,status="clear")]
    for r in result["checks"]:
        assert r["fixed_margin_mm"]==pytest.approx(.025-.1*r["error_mm"])
    with pytest.raises(ValueError):
        s.partition(limit,10,11,length=0)


def test_archive_fixed_vs_adjustable_and_position_sign():
    d=json.loads((s.DATA/"workcell-jacket-alignment-error-v1.json").read_bytes())
    old=json.loads((s.DATA/"workcell-jacket-crop-v1.json").read_bytes())
    for key in ("source","export"):
        assert d[key]["sha256"]==old[key]["sha256"]
        for case in d[key]["cases"]:
            margins=[r["fixed_margin_mm"] for r in case["checks"]]
            assert margins==sorted(margins,reverse=True)
            for r in case["checks"]:
                for sign,label in ((-1,"negative_capacity_mm"),(1,"positive_capacity_mm")):
                    e=sign*r["error_mm"]
                    band,=[b for b in case["bands"] if b["min_error_mm"]<=e<=b["max_error_mm"]]
                    assert band["status"]==("clear" if r[label]>s.WIDTH else "interference")
    short,medium,long=d["export"]["cases"]
    assert short["checks"][1]["fixed_margin_mm"]>0>short["checks"][2]["fixed_margin_mm"]
    assert medium["checks"][3]["negative_capacity_mm"]>s.WIDTH>medium["checks"][3]["positive_capacity_mm"]
