import json
import numpy as np
from projects.manipulator import embodiment_arch_probe_elastic_correction as model


def test_spectrum_and_zero_or_singular_controls():
    J=np.c_[np.diag([3.,2.,1.]),np.zeros((3,3))]
    d=np.array([.3,-.2,.1])
    state=model.correction(J,d)
    assert np.allclose(state["joint_delta_rad"],[-.1,.1,-.1,0,0,0])
    assert state["condition_number"]==3
    assert model.correction(J, np.zeros(3))["joint_delta_norm_rad"]==0
    J[2]=0
    singular=model.correction(J,d)
    assert singular["rank"]==2 and singular["joint_delta_rad"] is None


def test_exact_archive_and_signed_residuals():
    doc=model.study()
    root=model.torque.frontier.prior.support.grid.fixed.bc.ROOT
    assert (root/"embodiment-arch-probe-elastic-correction-v1.json").read_bytes() == (
        json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    assert sum(len(c["states"]) for r in doc["rows"] for c in r["designs"])==72
    for r in doc["rows"]:
        for c in r["designs"]:
            for s in c["states"].values():
                lo,hi=s["norm_bounds_rad"]
                assert lo <= s["joint_delta_norm_rad"] <= hi
                assert s["rank"]==3 and s["proposed_step_within_joint_limits"]
                assert np.linalg.norm(s["uncancelled_displacement_m"]) < 1e-20
                assert np.array_equal(s["linearized_corrected_residual_m"],s["raw_residual_m"]) or np.allclose(
                    s["linearized_corrected_residual_m"],s["raw_residual_m"],atol=1e-20,rtol=0)
