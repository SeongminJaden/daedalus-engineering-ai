import json

import pytest
from projects.manipulator import embodiment_indicator_tolerance_choice as study


def test_deadline_coverage_and_missing_upper():
    records=study.inventory()
    def screen(deadline,coverage,**changes):
        return study.choose(records,deadline,coverage,dict(study.CAPS,**changes))
    assert screen(1.5,"nominal")["selected"]=="3.66"
    assert screen(2.,"nominal")["selected"]=="3.60"
    paired=screen(2.,"nominal_lower")
    assert paired["selected"]=="3.60" and paired["candidates"]["3.66"]["status"]=="unknown"
    assert paired["candidates"]["3.60"]["samples"][1]["margins"]["stress_pa"]==pytest.approx(23.83163572225)
    both=screen(2.,"nominal_both")
    assert both["selected"] is None and all(c["status"]=="unknown" for c in both["candidates"].values())
    assert screen(1.5,"nominal_lower")["selected"] is None
    strict=screen(2.,"nominal_lower",stress_pa=91950.)
    assert strict["selected"] is None and strict["candidates"]["3.60"]["status"]=="ineligible"


def test_roundtrip_caps_and_missing_metrics():
    records=json.loads(json.dumps(study.inventory()))
    exact=records["3.60"]["-10"]["stress_pa"]
    assert study.choose(records,2.,"nominal_lower",dict(study.CAPS,stress_pa=exact))["selected"]=="3.60"
    records["3.60"]["-10"]["stress_pa"]=None
    d=study.choose(records,2.,"nominal_lower",study.CAPS)
    assert d["selected"] is None and d["candidates"]["3.60"]["status"]=="unknown"
    with pytest.raises(ValueError,match="Invalid coverage"):
        study.choose(records,float("nan"),"nominal",study.CAPS)


def test_changed_source_rejected(tmp_path):
    name=next(iter(study.PINS))
    (tmp_path/name).write_bytes((study.ROOT/name).read_bytes()+b" ")
    with pytest.raises(ValueError,match="Changed archive"):
        study.inventory(tmp_path)
