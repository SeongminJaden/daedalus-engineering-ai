import json
import math
import numpy as np
import pytest
from fractions import Fraction as Q
from projects.manipulator import embodiment_fixture_body_budget as s


def test_uniform_body_force_and_couple_closed_forms():
    length,ei,ga=2.,3.,6.
    row=dict(force_at_root_n_m=[0.,4.,0.],force_gradient_n_m2=[0.]*3,
             intrinsic_couple_nm_per_m=[0.,0.,-.5],distal_force_n=[0.]*3,distal_tip_moment_nm=[0.]*3)
    a,b,m=s.response(length,ei,ei,ga,row)
    root=4*length**2/2-.5*length
    assert m==pytest.approx([0.,0.,root])
    assert b==pytest.approx([length*root,0.])
    assert a==pytest.approx([4*length**4/(8*ei)-.5*length**3/(3*ei)+4*length**2/(2*ga),0.])


def test_archive_bounds_and_independent_root_balance():
    d=json.loads((s.ROOT/"embodiment-fixture-body-budget-v1.json").read_bytes())
    assert d["sample_count"]==768 and d["max_root_moment_component_error_nm"]<1e-9
    for p in d["periods"].values():
        w=p["lower_witness"]
        def evaluates(k):
            return sum((Q(a)+Q(b)/Q(k))**2 for a,b in zip(w["rigid_displacement_m"],w["root_coefficient_nm2"]))
        k=p["minimum_nm_rad"]
        assert evaluates(k)<=Q(d["budget_m"])**2<evaluates(math.nextafter(k,0.))
