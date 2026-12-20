import json
import math
import pytest

from projects.manipulator import embodiment_fixture_section_wall_margin as s


def test_zero_floor_matches_original_decisions_and_frozen_discrete_cases():
    old=s.ref.frozen("embodiment-fixture-section-wall-selector-v1.json",s.WALL_SHA)
    designs=s.evidence()
    for ref in old["decisions"]:
        got=s.choose(designs,ref["mass_cap_kg"],ref["nominal_cap_nm_rad"],minimum_margin_nm_rad=0.)
        assert got["selected"]==ref["selected"] and got["ranked_eligible"]==ref["ranked_eligible"]
    output=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-margin-v1.json").read_bytes())
    assert output==s.study(floors=(0.,1.,36500.,37000.))
    assert all(d["station02"]["status"]=="unassessed" for d in designs if d["actual_wall_mm"]==6.1)


def test_inclusive_margin_switches_walls_and_detects_impossible_caps():
    designs=s.evidence()
    def selected(mass,cap,floor):
        return s.choose(designs,mass,cap,minimum_margin_nm_rad=floor)["selected"]
    assert selected(.81,2_010_000,1.)==[dict(actual_wall_mm=6.10,updates=4)]
    assert selected(.81,2_030_000,36500.)==[dict(actual_wall_mm=6.10,updates=3)]
    assert not selected(.79,2_030_000,1.)
    assert not selected(.81,2_010_000,36500.)
    peak=max(d["minimum_effective_margin_nm_rad"] for d in designs)
    assert selected(.81,2_030_000,peak) and not selected(.81,2_030_000,math.nextafter(peak,math.inf))
    with pytest.raises(ValueError):
        selected(.81,2_030_000,-1.)


@pytest.mark.parametrize("available", [None, math.nan, math.inf, -math.inf])
def test_unassessed_available_margin_cannot_pass(available):
    design=dict(s.evidence()[0], minimum_effective_margin_nm_rad=available)
    result=s.choose([design], .81, 2_030_000, minimum_margin_nm_rad=0.)
    assert result["selected"]==[]
    assert result["checks"][0]["effective_margin_surplus_nm_rad"] is None
    assert result["checks"][0]["reasons"]==["effective_stiffness_margin_unassessed"]
