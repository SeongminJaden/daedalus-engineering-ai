import numpy as np
import pytest

from scripts.audit_web_pin_timing import compare, lift_intervals
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def test_event_order_and_frozen_control():
    animated, frozen = build()
    same = compare(animated)
    assert same["source"] == same["supplied"]
    assert same["source"]["second_minus_first_start_s"] == pytest.approx(.25)
    assert same["source"]["overlap_s"] == pytest.approx(.25)
    stopped = compare(frozen)["supplied"]
    assert stopped["overlap_s"] == 0
    assert stopped["second_minus_first_start_s"] is None


def test_swapped_channels_reverse_order():
    animated, _ = build()
    doc, data = parse(animated)
    a, b = doc["animations"][0]["channels"]
    a["target"]["node"], b["target"]["node"] = b["target"]["node"], a["target"]["node"]
    swapped = compare(encode(doc, data))["supplied"]
    assert swapped["second_minus_first_start_s"] == pytest.approx(-.25)
    assert swapped["overlap_s"] == pytest.approx(.25)


def test_multiple_intervals_and_unknown():
    xyz = np.zeros((5, 3))
    xyz[:, 1] = [0, 1, 0, 1, 0]
    intervals = lift_intervals(("linear", np.linspace(0, 1, 5), xyz), .5)
    assert intervals == [[.125, .375], [.625, .875]]
    assert lift_intervals(None, .5) is None
    with pytest.raises(ValueError):
        lift_intervals(None, float("nan"))
