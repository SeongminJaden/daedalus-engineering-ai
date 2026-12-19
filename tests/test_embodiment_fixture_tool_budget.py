import json
import numpy as np
import pytest
from projects.manipulator import embodiment_fixture_tool_budget as s


def test_zero_lever_and_rotation_about_root():
    end,root=np.array([3.,4.]),np.array([6.,-4.])
    m=np.array([10.,2.,3.])
    slope=np.array([0.,-.02,.01])
    a,b,*_=s.propagate(end,root,slope,m,np.zeros(3))
    assert np.array_equal(a,np.r_[0.,end]) and np.array_equal(b,np.r_[0.,root])
    lever=np.array([.1,.05,-.03])
    a,b,_,_=s.propagate(end,root,slope,m,lever)
    assert b==pytest.approx(np.cross([0.,2.,3.],lever+[2.,0.,0.]))
    assert a==pytest.approx(np.r_[0.,end]+np.cross(slope,lever))


def test_infeasible_witness_beyond_budget_for_all_positive_stiffness():
    d=json.loads((s.ROOT/"embodiment-fixture-tool-budget-v1.json").read_bytes())
    for p in d["periods"].values():
        w=p["infeasible_witness"]
        a,b=np.array(w["rigid_tool_m"]),np.array(w["root_tool_coefficient_nm2"])
        reciprocal=max(0.,-a@b/(b@b))
        assert np.linalg.norm(a+reciprocal*b)>d["budget_m"]
        hit=p["peak_at_forearm_end_stiffness"]
        witness=hit["witness"]
        actual=np.array(witness["rigid_tool_m"])+np.array(witness["root_tool_coefficient_nm2"])/p["forearm_end_minimum_nm_rad"]
        assert np.linalg.norm(actual)==pytest.approx(hit["tool_displacement_m"])
