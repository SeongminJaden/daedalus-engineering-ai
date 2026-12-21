from fractions import Fraction
import json

import pytest

from scripts.encoder_phase_drift import ROOT, accumulate, study


def test_wrapped_loss_and_periodic_reset_of_sampling_phase():
    intervals = [dict(start=0.,end=.25,count=2046),dict(start=.25,end=1.,count=2048)]
    assert accumulate(intervals,4,Fraction(0))["fraction_by_lost_count"] == {"0":.75,"8":.25}
    assert accumulate(intervals,4,Fraction(1,4))["fraction_by_lost_count"] == {"2":1.}
    assert accumulate(intervals,2,Fraction(-1,8))["fraction_by_lost_count"] == {"0":.625,"2":.25,"4":.125}
    with pytest.raises(ValueError):
        accumulate(intervals[1:],2,Fraction(0))


def test_mean_is_preserved_but_tail_changes():
    data = study()
    assert data == json.loads((ROOT/"encoder-web-615-drift.json").read_bytes())
    for row in data["rows"]:
        assert len({t["mean_deficit_deg"] for t in row["trials"]})==1
        if row["scene"]=="source" or row["exposure_us"]==4.:
            assert all(t["max_deficit_deg"]==0 for t in row["trials"])
    fixed, slow, fast = next(r["trials"] for r in data["rows"] if r["exposure_us"]==4.39)
    assert fixed["any_loss_fraction"] < slow["any_loss_fraction"] < fast["any_loss_fraction"]
    assert [t["max_deficit_deg"] for t in (fixed,slow,fast)]==[70.3125,4.21875,.703125]
