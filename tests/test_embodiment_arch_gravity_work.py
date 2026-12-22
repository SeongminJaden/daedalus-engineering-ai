import numpy as np
import pytest
from projects.manipulator import embodiment_arch_gravity_work as work


def test_zero_motion_reversal_and_invalid_dimensions():
    _,arm=work.origin.prior.arms()
    a=np.zeros(arm.dof)
    b=np.linspace(.1,-.2,arm.dof)
    assert work.segment(arm,a,a)["joint_work_j"]==[0.]*arm.dof
    forward=np.array(work.segment(arm,a,b)["joint_work_j"])
    reverse=np.array(work.segment(arm,b,a)["joint_work_j"])
    assert max(abs(forward))>.01
    np.testing.assert_allclose(forward,-reverse,atol=1e-12)
    with pytest.raises(ValueError):
        work.segment(arm,[1],b)


def test_matched_design_pair_and_energy_closure():
    cases=work.study()["cases"]
    for thin,thick in (cases[:2],cases[2:]):
        assert thin["reference_sha256"]==thick["reference_sha256"]
        assert thin["design_sha256"]!=thick["design_sha256"]
        for c in (thin,thick):
            assert len(c["segments"])==3
            assert all(abs(s["closure_error_j"])<1e-10 for s in c["segments"])
