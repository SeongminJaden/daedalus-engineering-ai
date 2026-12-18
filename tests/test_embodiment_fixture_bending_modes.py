import json
import math
import pytest
from projects.manipulator import embodiment_fixture_bending_modes as modes


def test_unloaded_solution_and_heavy_mass_spring_limit():
    length, rigidity, density = .4, 200., 1.5
    bare = modes.first_mode(length,rigidity,density,0.)
    expected = 1.875104068711961**2*math.sqrt(rigidity/(density*length**4))/(2*math.pi)
    assert bare["frequency_hz"] == pytest.approx(expected,rel=1e-11)
    heavy = 600.
    stiffness = 3*rigidity/length**3
    assert modes.first_mode(length,rigidity,density,heavy)["frequency_hz"] == pytest.approx(
        math.sqrt(stiffness/heavy)/(2*math.pi),rel=.0002)
    with pytest.raises(ValueError):
        modes.first_mode(length,rigidity,density,-1.)


def test_live_archive_and_plane_mass_sensitivity():
    d = modes.study()
    assert d == json.loads((modes.ROOT/"embodiment-fixture-bending-modes-v1.json").read_bytes())
    rows = d["scenarios"]
    assert rows["distal_links_and_payload"]["tip_mass_kg"] == sum(d["distal_link_masses_kg"].values())+d["payload_kg"]
    for plane in ("deflection_y","deflection_z"):
        bare, distal, loaded = (rows[name]["modes"][plane]["frequency_hz"]
                                for name in ("bare","distal_links","distal_links_and_payload"))
        assert bare > distal > loaded > 0.
