import json
import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_fixed_clearance as m


def test_tick_pair_reproduction_and_minima():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-fixed-clearance-v1.json").read_text())
    m.fb.bc.verify(doc)
    assert m.study()==doc
    for rate in doc["rates"].values():
        assert rate["observed_sampled_pass"] and rate["sample_count"]==73
        assert not rate["failed"]
        for k,site in rate["minima"]["observed"].items():
            assert site==rate["minima"]["prescribed"][k]
            assert site["tick"]==0
            delta=rate["minima"]["observed_minus_prescribed"][k]
            assert delta["margin_m"]==delta["observed_margin_m"]-delta["prescribed_margin_m"]<0
            assert delta["tick"]==56


def test_detects_contact_and_truncated_clock():
    _,_,pair,_,_,arm,_=m.previous.model.source.matched.inputs()
    start=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    down=np.zeros(arm.dof)
    down[1]=-np.pi/2
    row=m.compare(arm,start,[down],[start],True)
    assert not row["observed_sampled_pass"]
    assert any(f["channel"]=="ground" and f["observed"]=="touch_or_below" for f in row["failed"])
    assert not m.compare(arm,start,[start],[start,start],False)["observed_sampled_pass"]
    with pytest.raises(ValueError,match="clock"):
        m.compare(arm,start,[start],[start,start],True)
