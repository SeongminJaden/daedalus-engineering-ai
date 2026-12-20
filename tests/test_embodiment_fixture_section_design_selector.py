import json
import math
import pytest
from projects.manipulator import embodiment_fixture_section_design_selector as s


def test_original_caps_and_exact_rating_boundaries():
    archive=json.loads((s.ref.ROOT/"embodiment-fixture-section-design-selector-v1.json").read_bytes())
    assert archive==s.study()
    ds=archive["designs"]
    assert all(d["checked_cases"]==12 and not d["failed_cases"] for d in ds)
    assert [r["selected_updates"] for r in archive["decisions"]]==[[],[4],[3]]
    for cap,expected in ((2_006_224,[]),(2_006_225,[4]),(2_025_876,[4]),(2_025_877,[3])):
        assert s.choose(ds,cap)["selected_updates"]==expected


def test_failures_missing_rows_ties_and_invalid_inputs():
    design=dict(updates=3,nominal_stiffness_nm_rad=10.,checked_cases=12,failed_cases=[],worst_transfer_rms_m=.01)
    second=dict(design,updates=4)
    assert s.choose([design,second],10.)["selected_updates"]==[3,4]
    for invalid in (dict(design,checked_cases=11),dict(design,failed_cases=["failed"]),dict(design,worst_transfer_rms_m=None)):
        result=s.choose([invalid],100.)
        assert result["status"]=="no_feasible_design"
        assert result["design_checks"][0]["reasons"]==["incomplete_or_failed_development_evidence"]
    for cap in (0.,-1.,math.inf,math.nan):
        with pytest.raises(ValueError,match="cap"):
            s.choose([design],cap)
