import json
import pytest
from projects.manipulator import embodiment_behavior_clone_preflight as m


def test_archive_and_abstentions():
    d=m.study()
    assert d==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-preflight-v1.json").read_text())
    for wall in (2,3):
        r=d["static_selection"][str(wall)]
        assert r["nominal"]["selected_wall_mm"]==wall and r["correct_corners"]==r["corners"]==16
    controls=d["abstention_controls"]
    assert controls["relaxed_0p1_nm"]["status"]=="ambiguous"
    assert controls["midpoint_observations"]["status"]=="inconsistent"
    assert all(r["selected_wall_mm"] is None for r in controls.values())


def test_acquisition_break_even():
    d=m.study()
    limit=d["full_transfer_break_even_per_hold_s"]
    for change,expected in [(-.001,.002),(0.,0.),(.001,-.002)]:
        t=m.timing(d["matched_cycle_s"],d["reactive_cycle_s"],2.,limit+change)
        assert t["reactive_minus_preflight_s"]==pytest.approx(expected)
    with pytest.raises(ValueError):
        m.timing(4.,6.,2.,-.1)
