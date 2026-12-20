import json
from types import SimpleNamespace

import numpy as np
import pytest
from projects.manipulator import embodiment_fixture_section_ramp_stress as s


def test_simultaneous_bending_and_displacement_at_the_same_point():
    section=SimpleNamespace(outer_width_m=2.,outer_height_m=4.)
    props=SimpleNamespace(area_m2=1.,i_x_m4=2.,i_y_m4=4.)
    link=SimpleNamespace(genome=SimpleNamespace(section=section,section_properties=lambda:props))
    row=s.matched_point(dict(tick=11,time_s=11/192),link,np.array([999.,8.,-3.]),
                        np.array([1.,2.,3.]),np.array([s.SUPPORT,0.,0.]))
    assert abs(row["bending_pa"]) == 5.
    assert row["displacement_m"] == pytest.approx(17.**.5)


def test_peak_pairs_consistent_with_prior_support_sizing():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-ramp-stress-v1.json").read_bytes())
    previous=s.ref.frozen("embodiment-fixture-section-ramp-v1.json",s.RAMP_SHA)
    for c in d["cases"]:
        stress,disp=(c["peaks"][k] for k in ("bending_pa","displacement_m"))
        assert abs(stress["bending_pa"]) >= abs(disp["bending_pa"])
        assert disp["displacement_m"] >= stress["displacement_m"]
        assert c["prefix_sha256"]==previous[c["schedule"]]["prefix_sha256"]
        for point in (stress,disp):
            assert point["time_s"]==point["tick"]/192
        prior=previous[c["schedule"]]["structure"]
        assert (disp["displacement_m"]<=previous["budget_m"])==(s.SUPPORT>=prior["minimum_nm_rad"])
