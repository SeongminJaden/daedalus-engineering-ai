import json
import numpy as np
import pytest

from projects.manipulator import embodiment_payload_estimate as fit
from projects.manipulator import embodiment_riser_bracket_estimator as model


def test_bracket_subtracted_at_observed_midpoint_without_changing_applied_torque(monkeypatch):
    a = np.ones(6)
    rows = [dict(start_s=0.,end_s=0.,q_rad=(-a).tolist(),qd_rad_s=(-a).tolist(),applied_nm=None),
            dict(start_s=0.,end_s=.5,q_rad=(3*a).tolist(),qd_rad_s=a.tolist(),applied_nm=(3*a).tolist())]
    monkeypatch.setattr(fit,"inverse_dynamics",lambda *args: a)
    monkeypatch.setattr(fit,"point_terms",lambda *args: (np.zeros((6,6)),2*a,0*a))
    def known(arm,q,v,acc):
        np.testing.assert_array_equal(q,a)
        np.testing.assert_array_equal(v,0*a)
        np.testing.assert_array_equal(acc,4*a)
        return .6*a
    assert fit.estimate(None,rows,intervals=1)["mass_kg"] == pytest.approx(1.)
    assert fit.estimate(None,rows,intervals=1,known_torque=known)["mass_kg"] == pytest.approx(.7)
    np.testing.assert_array_equal(rows[1]["applied_nm"],3*a)


def test_archive_preserves_failure_controls_and_fit_cutoff():
    fixture = model.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    row=json.loads((fixture.ROOT/"embodiment-riser-bracket-estimator-v1.json").read_text())
    old=fixture.load(model.PARENT,model.PARENT_SHA)
    assert row["uncompensated"]==old["uncompensated"] and row["torque_only"]==old["compensated"]
    control, adjusted=(row["fit"][k] for k in ("uncorrected","bracket_aware"))
    assert control["mass_kg"]==row["torque_only"]["rigid"]["fitted_mass_kg"]
    assert adjusted["mass_kg"]==row["torque_and_estimator"]["rigid"]["fitted_mass_kg"]
    assert control["raw_history_sha256"]==adjusted["raw_history_sha256"]
    assert adjusted["intervals"]==48 and adjusted["last_sample_s"]==.5 and adjusted["update_s"]==49/96
    assert row["plant_bracket_calls"]==4*row["structural_samples"] and row["torque_updates"]==384
    assert row["torque_and_estimator"]["max_joint_wrench_residual_nm"]<1e-11


def test_joint_tracking_and_hold_verdict():
    fixture = model.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    row = json.loads((fixture.ROOT/"embodiment-riser-bracket-estimator-v1.json").read_text())
    case = row["torque_and_estimator"]
    rigid = case["rigid"]
    assert row["uncompensated"]["failure_reasons"] == ["tracking"]
    assert row["torque_only"]["failure_reasons"] == ["dwell"]
    assert case["status"] == "pass" and not case["failure_reasons"]
    assert rigid["transfer_rms_m"] <= row["limits"]["tracking_cap_m"]
    assert rigid["criterion"]["first_confirmed_s"] == 2.25
    assert rigid["clip_count"] == 0 and rigid["travel"]["rad"] > 0
    assert case["peak_displacement_m"] < row["limits"]["displacement_limit_m"]
    assert case["support_headroom_nm_rad"] >= row["limits"]["required_margin_nm_rad"]
