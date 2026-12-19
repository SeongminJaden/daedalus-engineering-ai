from fractions import Fraction
import json
import math
import pytest
from projects.manipulator import embodiment_fixture_stiffness_budget as s
from projects.manipulator.embodiment_fixture_load import ROOT


def test_shared_bound_and_weaker_float():
    x=dict.fromkeys(s.PLANES,1.)
    d=s.solve(.37,x,x,dict.fromkeys(s.PLANES,2.))
    k=d["minimum_common_stiffness_nm_rad"]
    assert set(d["governing_planes"])==set(s.PLANES)
    exact=Fraction(.37)**2
    assert Fraction(math.nextafter(k,0)) < exact <= Fraction(k)


def test_boundaries_zero_force_invalid_and_archive():
    x=dict.fromkeys(s.PLANES,1.)
    assert s.solve(1.,x,x,x)["status"]=="rigid_only"
    assert s.solve(1.,x,dict.fromkeys(s.PLANES,0.),dict.fromkeys(s.PLANES,0.))["status"]=="no_load"
    assert s.solve(1.,x,x,dict.fromkeys(s.PLANES,.99))["status"]=="infeasible"
    with pytest.raises(ValueError):
        s.solve(1.,x,{},x)
    assert s.study()==json.loads((ROOT/"embodiment-fixture-stiffness-budget-v1.json").read_bytes())
