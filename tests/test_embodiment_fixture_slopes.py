import json
import numpy as np
from scipy.spatial.transform import Rotation
from projects.manipulator.embodiment_fixture_slopes import ROOT, extrema, task_twist
from projects.manipulator.embodiment_path import waypoints


def test_world_twist_matches_independent_finite_difference():
    rows=waypoints(("a",[.1,.2,0.],[27,-18,34]),("b",[.13,.25,.04],[-13,48,32]),1000)
    a,b=rows[329],rows[331]
    dt=.004
    speed=np.subtract(b["position_base_m"],a["position_base_m"])/dt
    w=(Rotation.from_matrix(b["rotation_base"])*Rotation.from_matrix(a["rotation_base"]).inv()).as_rotvec()/dt
    np.testing.assert_allclose(task_twist(rows[0],rows[-1],.33,2.),np.r_[speed,w],rtol=7e-6,atol=1e-12)
    np.testing.assert_array_equal(task_twist(rows[0],rows[-1],1.,2.),np.zeros(6))


def test_interior_extremum_and_matched_archive():
    np.testing.assert_allclose(extrema([0.,-1.,1.,0.],1.),[(0.,.25),(-1.,1.),(-2.,-2.)])
    cells=json.loads((ROOT/"embodiment-fixture-slopes-v1.json").read_bytes())["cases"]
    assert len(cells)==8
    for cell in cells:
        fd,jac=cell["finite_difference"],cell["task_jacobian"]
        assert jac["sites"]==fd["sites"]==108
        assert jac["kinematics_pass"] and fd["kinematics_pass"]
        assert jac["sampled_peak"]["error_m"] < fd["sampled_peak"]["error_m"]
