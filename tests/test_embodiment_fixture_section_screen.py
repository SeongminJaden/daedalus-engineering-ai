import json
import pytest
from projects.manipulator import embodiment_fixture_section_screen as s


def test_redesign_changes_only_forearm_section_and_mass():
    arm=next(a for role,_,a in s.frozen_arms() if role=="candidate")
    variant=s.section_arm(arm,(80,100,6))
    assert arm.link("forearm").genome.section.outer_width_m==.05
    assert variant.link("forearm").length_m==arm.link("forearm").length_m
    assert variant.joints==arm.joints
    assert variant.link("forearm").mass_kg(s.DENSITY)>arm.link("forearm").mass_kg(s.DENSITY)


def test_archive_inertias_and_verdicts():
    d=json.loads((s.ROOT/"embodiment-fixture-section-screen-v1.json").read_bytes())
    arm=next(a for role,_,a in s.frozen_arms() if role=="candidate")
    l=arm.link("forearm").length_m
    assert len({c["variant_sha256"] for c in d["cases"]})==len(s.SECTIONS)
    for c in d["cases"]:
        assert c["variant_sha256"]==s.digest([d["reference_design_sha256"],"forearm_width_height_wall_mm",c["width_height_wall_mm"]])
        w,h,t=(x/1000 for x in c["width_height_wall_mm"])
        area=w*h-(w-2*t)*(h-2*t)
        assert c["mass_kg"]==pytest.approx(area*l*s.DENSITY)
        ix=(w*h**3-(w-2*t)*(h-2*t)**3)/12
        iy=(h*w**3-(h-2*t)*(w-2*t)**3)/12
        assert c["principal_inertias_at_com_kg_m2"][0]==pytest.approx((ix+iy)*l*s.DENSITY)
        assert c["specified_support_passes"]==(c["peaks"]["specified_support"]["displacement_m"]<=d["budget_m"])
    assert not d["cases"][0]["finite_solution"]
