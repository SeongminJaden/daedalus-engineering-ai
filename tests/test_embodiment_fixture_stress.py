import json
import numpy as np
import pytest
from projects.manipulator import embodiment_fixture_stress as stress


def test_signed_corner_values_for_tension_and_biaxial_bending():
    _,_,arm=next(stress.frozen_arms())
    link=arm.link("forearm")
    p=link.genome.section_properties()
    f=[3*p.area_m2,999.,-20.]
    m=[999.,2*p.s_y_m3,5*p.s_x_m3]
    values=stress.corners(link,f,m)
    assert values==pytest.approx({(-1,-1):6.,(-1,1):10.,(1,-1):-4.,(1,1):0.})
    assert np.mean(list(values.values()))==pytest.approx(3.)


def test_same_corner_change_and_static_control_for_all_cells():
    report=json.loads((stress.ROOT/"embodiment-fixture-stress-v1.json").read_text())
    assert sum(r["sites"] for r in report["cases"])==864
    assert sum(r["corner_evaluations"] for r in report["cases"])==3456
    assert all(r["max_gravity_signed_corner_validation_error_pa"]<1e-6 for r in report["cases"])
    for cell in report["cases"]:
        peaks=cell["peaks"]
        w=peaks["increase_in_magnitude_pa"]
        assert w["value_pa"]==pytest.approx(abs(w["effective_pa"])-abs(w["gravity_pa"]))
        assert peaks["absolute_signed_change_pa"]["value_pa"]>=w["value_pa"]-1e-8
        assert w["value_pa"]>=peaks["dynamic_magnitude_pa"]["value_pa"]-peaks["gravity_magnitude_pa"]["value_pa"]-1e-8
