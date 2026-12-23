import json

import numpy as np
from projects.manipulator import embodiment_arch_probe_applied_correction as model


def test_archive_reproduction_limits_and_nonlinear_sign():
    d=model.study()
    archive=model.frontier.prior.support.grid.fixed.bc.ROOT/"embodiment-arch-probe-applied-correction-v1.json"
    assert archive.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    states=[s for r in d["rows"] for c in r["designs"] for s in c["states"].values()]
    assert len(states)==72
    for s in states:
        assert s["after"]["q_rad"] == (np.asarray(s["before"]["q_rad"])+s["joint_delta_rad"]).tolist()
        assert np.linalg.norm(s["loaded_minus_original_rigid_m"]) < 1e-11
        assert s["before"]["load"] != s["after"]["load"]
    assert any(s["loaded_error_change_m"]>0 for s in states)
    assert any(s["loaded_error_change_m"]<0 for s in states)
    zero, tiny=d["controls"]
    assert zero["before"]==zero["after"] and zero["joint_delta_norm_rad"]==0
    assert tiny["after"]["load"]["tcp_displacement_m"]>0
    assert tiny["joint_delta_norm_rad"] < 1e-11
    assert np.linalg.norm(tiny["loaded_minus_original_rigid_m"]) < 1e-15
