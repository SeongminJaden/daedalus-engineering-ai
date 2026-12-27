import pytest
from projects.manipulator import embodiment_grating_rectangular_anchor as s


def test_cube_law_and_rounding():
    d=s.audit()
    m=d["material"]
    f=[1.3,-2.7,.02]
    base=s.rectangular(.155,f,.004,.004,m)
    deep=s.rectangular(.155,f,.004,.008,m)
    assert deep["dominant_bending_m"]==pytest.approx(base["dominant_bending_m"]/8)
    assert deep["remainder_bound_m"]<=base["remainder_bound_m"]
    h=d["design"]
    assert h["height_m"]-h["increment_m"]<h["continuous_height_bound_m"]<=h["height_m"]


def test_mass_ledger_and_unchanged_child():
    d=s.audit()
    src=s.io.read(s.io.choice.ROOT,s.SOURCE)
    assert all(d["checks"].values())
    for c,o in zip(d["cases"],src["rows"],strict=True):
        for r,p in zip(c["samples"],o["samples"],strict=True):
            assert r["lug"]==p["bars"]["lug"]
            assert r["anchor"]["deflection_bound_m"] <= d["material"]["illustrative_tip_limit_m"]
    assert d["remaining_mass_for_fittings_kg"]==pytest.approx(src["remaining_mass_for_fittings_kg"]+src["bar_masses_kg"]["anchor"]-d["anchor_mass_kg"])
    assert d["remaining_moving_mass_at_50mm_kg"]==src["remaining_moving_mass_at_50mm_kg"]
