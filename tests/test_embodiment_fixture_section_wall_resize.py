from fractions import Fraction
import json
import math
import pytest

from projects.manipulator import embodiment_fixture_section_wall_resize as s


def test_full_interval_and_first_representable_rating():
    case = dict(lower_nm_rad=100., verified_upper_nm_rad=125., upper_source="full_interval")
    rating, checks = s.size([case], 1.)
    assert Fraction(math.nextafter(rating, -math.inf)) * 9 / 10 < 101 <= Fraction(rating) * 9 / 10
    assert checks[0]["lower_pass"] and checks[0]["upper_status"] == "verified"
    assert s.size([case], 20.)[1][0]["upper_status"] == "infeasible_upper_bound"
    assert s.size([dict(case, upper_source="passing_nominal_witness")], 20.)[1][0]["upper_status"] == "unassessed_above_upper_witness"
    assert s.size([dict(case, verified_upper_nm_rad=rating)], 1.)[1][0]["upper_status"] == "verified"
    with pytest.raises(ValueError):
        s.size([case], math.nan)


def test_archive_and_verified_selection():
    data = s.study()
    assert data == json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-resize-v1.json").read_bytes())
    decisions = {(r["mass_cap_kg"], r["nominal_cap_nm_rad"], r["required_margin_nm_rad"]):r for r in data["decisions"]}
    def design(w,n):
        return [dict(actual_wall_mm=w,updates=n)]
    r = decisions[.81, 2030000, 1.]
    assert r["fixed_selected"] == design(6.1,3) and r["resized_selected"] == design(5.9,3)
    r = decisions[.81, 2030000, 37000.]
    assert r["resized_selected"] == design(6.1,4) and r["unresolved_competitors"] == design(6.1,3)
    assert not decisions[.81,2010000,37000.]["unresolved_competitors"]
    assert not decisions[.79,2010000,37000.]["resized_selected"]
    assert all(r["status"]=="unassessed" for r in data["station02_at_frozen_ratings"] if r["actual_wall_mm"]==6.1)
