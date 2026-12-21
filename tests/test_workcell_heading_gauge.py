import json

import pytest

from scripts.workcell_heading_gauge import CAP_UM, largest_gauge, study, travel


def test_diameter_cap_and_strict_clearance():
    assert largest_gauge(.3) == CAP_UM
    assert largest_gauge(0.) == CAP_UM - 1
    assert largest_gauge(-.5) == CAP_UM - 2
    assert largest_gauge(-.499) == CAP_UM - 1


def test_gauge_boundary_with_triangle_witnesses():
    d = study()
    assert d == json.loads((travel.ROOT / "workcell-heading-gauge-400.json").read_bytes())
    assert d["common_diameter_um"] == min(r["individual_um"] for r in d["rows"]) == 19929
    failures = []
    for row in d["rows"]:
        small, larger, original = row["checks"]
        assert small["first_contact_mm"] is None and original["first_contact_mm"] is not None
        assert small["slack_um"] - larger["slack_um"] == pytest.approx(.5)
        if larger["first_contact_mm"] is not None:
            assert larger["continuous_upper_um"] < 0
            failures.append(row["name"])
    assert failures == ["bushing-3-7"]
