import json
import math
from fractions import Fraction as Q
from projects.manipulator import embodiment_fixture_moment_budget as s


def test_opposing_contributions_require_upper_and_lower_stiffness():
    lo,hi=s.bounds([2.,0.],[-4.,0.],1.)
    assert Q(s.value(lo-1))<Q(4,3)<=Q(s.value(lo))
    assert s.value(hi)==4.
    assert s.bounds([2.,0.],[4.,0.],1.) is None
    assert s.bounds([1.,0.],[1.,0.],1.) is None


def test_tip_moment_signs_and_force_cancel_root_rotation():
    p=dict.fromkeys(s.PLANES,dict(total_m_per_n=3.,bending_m_per_n=2.))
    a,b=s.coefficients(2.,p,[0,2.,-3.],[0,-6.,-4.])
    assert b==[0.,0.] and a==[0.,0.]
    a,b=s.coefficients(2.,p,[0.,0.,0.],[0.,4.,3.])
    assert a==[4.5,-6.] and b==[6.,-8.]


def test_witness_attains_boundary():
    d=json.loads((s.ROOT/"embodiment-fixture-moment-budget-v1.json").read_bytes())
    for p in d["periods"].values():
        k=Q(p["minimum_nm_rad"])
        w=p["lower_witness"]
        def mag2(k):
            return sum((Q(x)+Q(y)/k)**2 for x,y in zip(w["rigid_displacement_m"],w["root_coefficient_nm2"]))
        assert mag2(k)<=Q(d["budget_m"])**2<mag2(Q(math.nextafter(float(k),0.)))
