import numpy as np
import pytest

from projects.manipulator import embodiment_annular_gravity as study


def test_opposing_gravity_and_residual_require_negative_cross_term():
    applied=np.array([[1.,3.,0.,0.,0.,0.],[3.,1.,0.,0.,0.,0.]])
    gravity=np.array([[2.,1.,0.,0.,0.,0.],[4.,1.,0.,0.,0.,0.]])
    m=study.decompose(applied,gravity)
    assert m["gravity_mean_square_nm2"][:2]==[10.,1.]
    assert m["residual_mean_square_nm2"][:2]==[1.,2.]
    assert m["twice_mean_gravity_residual_nm2"][:2]==[-6.,2.]
    assert m["applied_mean_square_nm2"][:2]==[5.,5.]
    assert m["max_closure_error_nm2"]==0.


def test_zero_gravity_assigns_entire_applied_trace_to_residual():
    t=np.arange(12.).reshape(2,6)
    m=study.decompose(t,np.zeros_like(t))
    assert m["gravity_rms_nm"]==[0.]*6
    assert m["residual_rms_nm"]==m["applied_rms_nm"]


@pytest.mark.parametrize("invalid",[np.empty((0,6)),np.zeros((1,5)),np.full((1,6),np.nan)])
def test_incomplete_or_nonfinite_input_rejected(invalid):
    with pytest.raises(ValueError):
        study.decompose(np.zeros((1,6)),invalid)
