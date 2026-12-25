import json
import numpy as np
import pytest
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_witness_touch as study


def test_exact_export_and_no_reset_or_fabricated_successor():
    d = study.audit()
    assert (json.dumps(d, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()
    parent = study.source.radial.previous.pinned(study.prefix.task.ARCHIVE, study.prefix.TASK_SHA)
    for drive, c in d["cases"].items():
        if "ak80" in drive:
            assert c["contact"] is None and c["prefix_marks"][-1]["status"] == "blocked"
        else:
            contact = c["contact"]
            assert contact["start_state"] == study.prefix.state(parent["cases"][drive]["marks"][-1]["run"]["trace"][-1])
            assert contact["initial_signed_depth_m"] == pytest.approx(contact["tcp_m"][1] - .183)
            assert contact["initial_normal_speed_m_s"] == pytest.approx(np.dot(contact["normal_jacobian"], contact["start_state"]["qd_rad_s"]))
            assert contact["initial_signed_depth_m"] < 0 and contact["initial_normal_speed_m_s"] < 0


def test_matches_registered_control_at_zero_depth():
    protocol = study.source.radial.previous.pinned(study.control.ARCHIVE, study.CONTROL_SHA)
    run = study.touch(.4, 0., .03, .75, protocol)
    old = study.control.simulate(.4, .03, protocol["stiffness_n_m"], protocol["contact_limit_n"], .75, True)
    for a,b in zip(run["samples"], old["samples"], strict=True):
        assert a["force_n"] == pytest.approx(b["force_n"], abs=1e-12)
        assert a["position_m"] == pytest.approx(b["position_m"], abs=1e-15)


def test_unilateral_force_and_independent_joint_caps():
    data = json.loads(study.ARCHIVE.read_bytes())
    contact, = [c["contact"] for c in data["cases"].values() if c["contact"]]
    for label,r in contact["conditions"].items():
        assert all(s["force_n"] == pytest.approx(1600*max(0,s["position_m"])) for s in r["samples"])
        cmd = np.array([s["command_n"] for s in r["samples"][:-1]])
        tau = np.asarray(contact["gravity_holding_nm"]) + np.outer(cmd, contact["normal_jacobian"])
        assert np.abs(tau).max(axis=0) == pytest.approx(r["peak_absolute_joint_torque_nm"])
        assert r["raw_force_pass"] == (label == "nominal")
        assert r["governed_force_pass"] and not r["torque_screen_pass"]
        assert abs(r["energy_balance_error_j"]) < 1e-8
