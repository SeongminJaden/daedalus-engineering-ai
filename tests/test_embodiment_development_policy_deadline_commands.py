import json
import numpy as np
from projects.manipulator import embodiment_development_policy_deadline_commands as study


def test_coupled_joint_terms_with_signed_cancellation():
    m=np.array([[2.,1.],[1.,3.]])
    ff,p,d=study.components(m,np.array([2.,-3.]),np.array([1.,-1.]),np.array([0.,2.]),np.array([1.,-2.]),2.,1.)
    np.testing.assert_equal(ff,[3.,-5.])
    np.testing.assert_equal(p,[4.,12.])
    np.testing.assert_equal(d,[0.,-5.])
    np.testing.assert_equal(ff+p+d,[7.,2.])


def test_signed_reconstruction_against_frozen_commands():
    data=study.study()
    assert data==json.loads((study.replay.budget.bc.ROOT/"embodiment-development-policy-deadline-commands-v1.json").read_text())
    source=study.replay.budget.load(*study.diagnostic.SOURCE)
    assert sum(len(c["records"]) for c in data["cases"])==16
    for c in data["cases"]:
        old,=[v for v in source["cases"] if (v["policy"],v["design_sha256"])==(c["policy"],c["design_sha256"])]
        for r in c["records"]:
            t=r["terms"]
            run,=[v for v in old["runs"] if v["plant_hz"]==r["plant_hz"]]
            actual=run["rows"][r["tick"]]
            np.testing.assert_array_equal(t["qd_ref_rad_s"],np.zeros(6))
            np.testing.assert_array_equal(t["qdd_ref_rad_s2"],np.zeros(6))
            np.testing.assert_allclose(t["reference_minus_actual_q_rad"],np.subtract(t["q_ref_rad"],actual["q_rad"]))
            total=np.add(t["feedforward_nm"],t["proportional_nm"])+t["derivative_nm"]
            np.testing.assert_allclose(total,actual["command"]["requested_nm"],rtol=0,atol=3e-14)
            np.testing.assert_allclose(np.clip(total,-10,10),actual["command"]["applied_nm"],rtol=0,atol=3e-14)
            assert t["clipped_joints"]==actual["command"]["clipped_joints"]==[]
