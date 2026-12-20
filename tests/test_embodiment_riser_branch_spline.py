import json
from types import SimpleNamespace
import numpy as np
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_riser_branch_spline as model


def test_extrema_detects_interknot_stop_violation_and_interior_speed_peak():
    joint=SimpleNamespace(name="joint",lower_limit=-.5,upper_limit=.5)
    rules=dict(speed_limit_rad_s=10.,acceleration_limit_rad_s2=20.)
    spline=CubicHermiteSpline([0.,1.],[[0.],[0.]],[[4.],[-4.]])
    r,=model.joint_ranges(spline,[joint],rules)
    assert r["max_rad"]==1. and not r["passes"]
    spline=CubicHermiteSpline([0.,1.],[[0.],[1.]],[[0.],[0.]])
    assert model.joint_ranges(spline,[joint],rules)[0]["peak_speed_rad_s"]==1.5


def test_frozen_path_matches_dense_checks_and_independent_polynomial_evaluation():
    root=model.ep.peak.ref
    result=json.loads((root.ROOT/"embodiment-riser-branch-spline-v1.json").read_bytes())
    parent=root.frozen(model.PARENT,model.PARENT_SHA)
    original,=(r for r in parent["cases"] if r["start_solution_index"]==1)
    assert result["q_rad"]==[r["q_rad"] for r in original["knots"]]
    assert len(result["samples"])==385 and result["samples"][-1]["time_s"]==2.
    assert result["sampled_gravity_pass"]==all(r["static_displacement_m"]<=1e-6 for r in result["samples"])
    for key,peak in result["peaks"].items():
        assert peak==max(result["samples"],key=lambda r:r[key])
    s=CubicHermiteSpline(result["times_s"],result["q_rad"],result["rates_rad_s"])
    t=np.linspace(0.,2.,12001)
    for i,j in enumerate(result["joints"]):
        assert np.min(s(t)[:,i])>=j["min_rad"]-1e-13 and np.max(s(t)[:,i])<=j["max_rad"]+1e-13
        assert np.max(abs(s(t,1)[:,i]))<=j["peak_speed_rad_s"]+1e-12
        assert np.max(abs(s(t,2)[:,i]))<=j["peak_accel_rad_s2"]+1e-11
