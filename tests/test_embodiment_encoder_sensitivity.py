import copy

import numpy as np
import pytest

from projects.manipulator.embodiment_encoder_sensitivity import quantize
from projects.manipulator import embodiment_payload_estimate as sizing


def test_encoder_ties_sign_and_evidence_isolation():
    row = dict(q_rad=[-.375,-.125,.125,.375,1.,8.],qd_rad_s=[-.75,-.25,.25,.75,1.,2.],
               start_s=.25,end_s=.5,applied_nm=[-.37,.41])
    original = copy.deepcopy(row)
    out, = quantize([row],.25,.5)
    assert row==original
    assert out["q_rad"]==[-.5,0.,0.,.5,1.,8.]
    assert out["qd_rad_s"]==[-1.,0.,0.,1.,1.,2.]
    assert (out["start_s"],out["end_s"],out["applied_nm"])==(.25,.5,row["applied_nm"])


def test_velocity_quantization_changes_inferred_mass_on_fixed_torque(monkeypatch):
    # Empty-arm inertia is unity. The payload supplies one Nm per kg at all six joints.
    monkeypatch.setattr(sizing,"inverse_dynamics",lambda arm,q,v,a,rho:a)
    monkeypatch.setattr(sizing,"point_terms",lambda *args:(np.zeros((6,6)),np.ones(6),np.zeros(6)))
    history = [dict(start_s=i,end_s=i+1,q_rad=[0.]*6,qd_rad_s=[i*.01]*6,applied_nm=[.56]*6)
               for i in range(25)]
    assert sizing.estimate(None,history)["mass_kg"]==pytest.approx(.55)
    assert sizing.estimate(None,quantize(history,.1,1.))["mass_kg"]==pytest.approx(.56)


@pytest.mark.parametrize("q,v",[(0.,.1),(.1,-1.),(float("nan"),.1),(.1,float("inf"))])
def test_invalid_step(q,v):
    with pytest.raises(ValueError,match="positive and finite"):
        quantize([],q,v)
