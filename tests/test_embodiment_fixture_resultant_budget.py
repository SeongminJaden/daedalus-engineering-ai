import json
import math
import pytest
from projects.manipulator import embodiment_fixture_resultant_budget as s
from projects.manipulator.embodiment_fixture_stiffness_budget import solve as axis_solve
from projects.manipulator.embodiment_fixture_load import ROOT


def test_single_axis_and_3_4_5_boundary():
    rigid=dict.fromkeys(s.PLANES,1.)
    loads=dict(zip(s.PLANES,(0.,4.)))
    k=s.solve(.5,rigid,loads,5.)["minimum_common_stiffness_nm_rad"]
    assert k==axis_solve(.5,rigid,loads,dict.fromkeys(s.PLANES,5.))["minimum_common_stiffness_nm_rad"]
    loads=dict(zip(s.PLANES,(-3.,4.)))
    assert s.solve(.5,rigid,loads,5.)["status"]=="rigid_only"
    assert s.solve(.5,rigid,loads,math.nextafter(5.,0.))["status"]=="infeasible"
    r=s.solve(.5,rigid,loads,10.)
    assert r["minimum_common_stiffness_nm_rad"]==.25
    assert r["displacement_m"]==[-6.,8.] and not r["previous_float_passes"]


def test_frozen_archive_and_zero_load():
    assert s.study()==json.loads((ROOT/"embodiment-fixture-resultant-budget-v1.json").read_bytes())
    assert s.solve(1.,dict.fromkeys(s.PLANES,1.),dict.fromkeys(s.PLANES,0.),0.)["status"]=="no_load"
    with pytest.raises(ValueError):
        s.solve(1.,{},dict.fromkeys(s.PLANES,0.),0.)
