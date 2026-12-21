from itertools import product
import json
import numpy as np
import pytest
from scipy.optimize import linprog
from projects.manipulator import embodiment_behavior_clone_payload_uncertainty as m


def test_separation_against_feasibility_lp():
    d=m.study()
    assert d==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-payload-uncertainty-v1.json").read_text())
    parent=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    for name,indices in (("j2_shoulder",[0]),("j3_elbow",[1]),("both",[0,1])):
        case=d["screens"][name]
        slopes=np.array(d["sensitivity_nm_per_kg"])[indices]
        diff=np.array(parent["model_difference_channels_nm"])[indices]
        mat=np.column_stack((slopes,-slopes))
        lhs=np.vstack((mat,-mat))
        rhs=np.r_[diff+.002,-diff+.002]
        r=case["first_ambiguous_radius_kg"]
        def feasible(bounds):
            return linprog([0,0],A_ub=lhs,b_ub=rhs,bounds=[bounds]*2).success
        if r is None:
            assert not feasible((0,None))
        else:
            assert not feasible((.25-r+1e-6,.25+r-1e-6))
            assert feasible((.25-r,.25+r))
            assert case["witness"]["at_limit"]["status"]=="ambiguous"
    assert d["unknown_offsets_control"]["status"]=="unknown_offsets"


def test_shared_mass_handles_noise_corners():
    d=m.study()
    p=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    centers={w:np.array(p["holding_torque_nm_by_wall"][str(w)])[1:3] for w in (2,3)}
    s=np.array(d["sensitivity_nm_per_kg"])
    o=np.array(p["calibrated_offsets_nm"])
    for w,mass,signs in product((2,3),(0,.25,1),product((-1,1),repeat=2)):
        raw=centers[w]+s*(mass-.25)+o+.001*np.array(signs)
        assert m.screen(raw,centers,s,o,.25,.001)["selected_wall_mm"]==w
    with pytest.raises(ValueError):
        m.intervals([1.],[2.],-.01)

    with pytest.raises(ValueError):
        m.screen([np.nan,0],centers,s,o,.25,.001)
    with pytest.raises(ValueError):
        m.screen(raw,centers,s,o,.25,-.001)
