import math
import pytest
from projects.manipulator import embodiment_grating_spring_standoff as study


def test_signed_outer_stock_projection():
    from types import SimpleNamespace as NS
    link = NS(length_m=.2,genome=NS(section=NS(outer_height_m=.08,outer_width_m=.06)))
    for axis,expected in (([1,0,0],.204),([-1,0,0],.004),([0,1,0],.044),([0,0,-1],.034)):
        assert study.standoff(link,axis,.003)==pytest.approx(expected)


def test_shifted_pins_and_added_load():
    d = study.audit()
    old = study.io.pinned(study.CONTROL)
    for c,b in zip(d["rows"],old["rows"],strict=True):
        for s,t in zip(c["samples"],b["samples"],strict=True):
            assert s["tick"]==t["tick"]
            assert math.dist(s["anchor_world_m"],t["anchor_world_m"])==pytest.approx(c["positive_axial_offset_m"])
            assert math.dist(s["anchor_world_m"],s["lug_world_m"])==pytest.approx(math.dist(t["anchor_world_m"],t["lug_world_m"]))
            assert min(s["tube_clearance_m"].values())>=d["allowance_m"]-1e-12
            assert s["extra_transverse_moment_nm"]==pytest.approx(s["spring_tension_n"]*c["positive_axial_offset_m"])
            assert all(h["pin_center_to_material_m"]>0 for h in s["attachment"].values())
    assert d["installed_qualification"] is None
