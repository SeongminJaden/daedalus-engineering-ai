import json
import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_path_load as pilot
from physics.dynamics.equations import mass_matrix


@pytest.fixture(scope="module")
def result():
    return pilot.study()


def test_two_sided_analytic_acceleration():
    q = np.array([[0.], [1.], [.25]])
    times = np.array([0., 1., 2.])
    samples = list(pilot.segment_samples(q,times,4))
    left,right = samples[4:6]
    np.testing.assert_allclose(left[2:4],right[2:4])
    slopes = [[0.],[.125],[0.]]
    spline = CubicHermiteSpline(times,q,slopes)
    np.testing.assert_allclose(left[-1],spline(np.nextafter(1.,0.),2))
    np.testing.assert_allclose(right[-1],spline(1.,2))
    assert not np.allclose(left[-1],right[-1])


def test_jump_equals_loaded_inertia_times_acceleration_change(result):
    source = json.loads((pilot.ROOT/"embodiment-path-v1.json").read_text())["paths"][0]["designs"]
    for case, design, (_,_,arm) in zip(result["cases"], source, pilot.frozen_arms()):
        n = pilot.SUBDIVISIONS
        left,right = case["samples"][n:n+2]
        assert [left["side"],right["side"]] == ["left","right"]
        assert left["time_s"] == right["time_s"]
        q = design["waypoints"][1]["q_rad"]
        mass = mass_matrix(arm,q,2700.) + pilot.point_terms(arm,q,np.zeros(6),.5,pilot.COM)[0]
        delta = np.subtract(right["qdd_rad_s2"],left["qdd_rad_s2"])
        np.testing.assert_allclose(np.subtract(right["requested_output_nm"],left["requested_output_nm"]),
                                   mass@delta, atol=1e-10)


def test_interior_errors_and_load_screen(result):
    for case in result["cases"]:
        rows = case["samples"]
        assert len(rows) == 12*9
        assert max(r["position_error_m"] for r in rows if r["side"] != "interior") < 1e-7
        assert case["sampled_maxima"]["position_error_m"]["value"] > 1e-5
        assert [s["passes"] for s in case["sampled_screens"]] == [True,False]
