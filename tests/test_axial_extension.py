"""Elastic axial strains of the gravity-loaded upper-arm and forearm tubes."""
import math

import pytest

from core.materials import get_material
from projects.manipulator.arm import Section, build_arm
from projects.manipulator.payload import screen
from projects.manipulator.payload_bending import beam_response


def test_vertical_series_springs_independent_solution_and_reversal():
    arm = build_arm()
    material = get_material(arm.material_id)
    poses = {"up":[0,math.pi/2,0,0,0,0],"down":[0,-math.pi/2,0,0,0,0]}
    data = beam_response(arm,poses,material,2.5,.5,(0,0,0),include_link_weight=False,
                         beam_axial_limit_m=1.)["tool_with_beam_axial_strain"]
    expected = 0.
    for link_name in ("upper_arm","forearm"):
        link = arm.link(link_name)
        section = link.genome.section
        h,w,t = section.outer_height_m,section.outer_width_m,section.wall_thickness_m
        area = h*w-(h-2*t)*(w-2*t)
        delta = 3*9.80665*link.length_m/(material.axial_modulus_pa()*area)
        expected += delta
        for pose,sign in [("up",-1),("down",1)]:
            tube = data["poses"][pose]["tubes"][link_name]
            assert tube["elongation_m"] == pytest.approx(sign*delta,rel=1e-12,abs=1e-18)
            assert tube["root_force_n"] == pytest.approx(sign*3*9.80665)
    for pose in poses:
        assert data["poses"][pose]["total_world_m"] == pytest.approx([0,-expected,0],abs=1e-17)


def test_distributed_weight_and_horizontal_control():
    arm = build_arm()
    material = get_material(arm.material_id)
    poses = {"vertical":[0,math.pi/2,0,0,0,0],"horizontal":[0]*6}
    data = beam_response(arm,poses,material,0,0,(0,0,0),beam_axial_limit_m=1.)
    rows = data["tool_with_beam_axial_strain"]["poses"]
    tube = rows["vertical"]["tubes"]["forearm"]
    link = arm.link("forearm")
    distal = sum(arm.link(n).mass_kg(material.density_kg_m3) for n in ("wrist_roll_body","wrist_pitch_body","tool_flange"))
    expected = -(distal+.5*link.mass_kg(material.density_kg_m3))*9.80665*link.length_m
    expected /= material.axial_modulus_pa()*link.genome.section_properties().area_m2
    assert tube["elongation_m"] == pytest.approx(expected,rel=1e-12)
    assert rows["horizontal"]["axial_world_m"] == [0,0,0]
    assert rows["horizontal"]["total_world_m"] == data["tool_bending"]["poses"]["horizontal"]["total_world_m"]


def test_wall_reduction_crosses_axial_displacement_allowance():
    q = {"upright":[0,math.pi/2,0,0,0,0]}
    r = screen([100]*6,3.,waypoints=q,section_overrides={"upper_arm":Section(.08,.06,.002),
               "forearm":Section(.07,.05,.002)},beam_axial_limit_m=3e-7)
    for key, expected, passed in [("baseline",.198444217646,True),("candidate",.363450928437,False)]:
        design = r[key]["tool_with_beam_axial_strain"]
        assert design["passes"] == passed and design["peak_pose"] == "upright"
        assert design["peak_m"]*1e6 == pytest.approx(expected)
    assert "tool_with_beam_axial_strain" not in screen([100]*6,3.,waypoints=q)


@pytest.mark.parametrize("limit",[-1,float("nan"),float("inf")])
def test_invalid_axial_limit(limit):
    with pytest.raises(ValueError,match="Axial"):
        screen([100]*6,beam_axial_limit_m=limit)
