import json

import pytest

from projects.manipulator import embodiment_arch_base_section_cost as cost


def test_archive_and_clearance_design_lineage():
    fixed = cost.stock.local.base.fixed
    archive = json.loads((fixed.bc.ROOT / "embodiment-arch-base-section-cost-v1.json").read_bytes())
    assert archive == cost.study()
    history = fixed.load(*cost.HEIGHT)
    passing = min(t["height_mm"] for t in history["trials"] if all(
        p["status"] == "positive_gap" for p in t["poses"].values()))
    assert [r["height_mm"] for r in archive["cases"]] == [90., passing]
    assert passing == 171.5625


def test_independent_four_strip_parallel_axis_and_blank_mass():
    for case in cost.study()["cases"]:
        b, h, t = .09, case["height_mm"] / 1000, .005
        web = h - 2*t
        area = 2*(b*t + web*t)
        iz = 2*(b*t**3/12 + b*t*((h-t)/2)**2 + t*web**3/12)
        iy = 2*(t*b**3/12 + web*t**3/12 + web*t*((b-t)/2)**2)
        p = case["properties"]
        assert p["i_about_link_z_m4"] == pytest.approx(iz, rel=1e-12, abs=0)
        assert p["i_about_link_y_m4"] == pytest.approx(iy, rel=1e-12, abs=0)
        assert p["area_m2"] == pytest.approx(area)
        assert p["mass_per_m_kg_m"] == pytest.approx(area*2670.)
        assert p["blank_mass_kg"] == pytest.approx(area*2670.*.15)
        assert p["ei_about_link_z_nm2"] == pytest.approx(70e9*iz)
        assert p["ei_about_link_y_nm2"] == pytest.approx(70e9*iy)
