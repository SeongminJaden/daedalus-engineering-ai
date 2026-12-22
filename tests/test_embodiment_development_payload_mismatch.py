import json
import numpy as np
from projects.manipulator import embodiment_development_payload_mismatch as model


def test_payload_grid_control_identity_and_common_first_command_state():
    prior=model.feedback.study_load.prior
    data=json.loads((prior.model.DATA/"embodiment-development-payload-mismatch-v1.json").read_text())
    assert data.pop("content_sha256")==prior.model._digest(data)
    original=prior.geom.task.postures.prior.load(*model.SOURCE)
    assert data["reference_sha256"]==original["reference_sha256"]
    controls={(r["plant_hz"],r["controller_payload_kg"]):r for r in original["runs"]}
    keys=set()
    for case in data["cases"]:
        r=case["run"]
        key=(r["plant_hz"],r["controller_payload_kg"])
        keys.add(key)
        if key in controls:
            assert r==controls[key] and case["reused_control"]
        initial=r["rows"][0]
        assert initial["q_rad"]==original["initial_q_rad"] and initial["v_rad_s"]==original["initial_qd_rad_s"]
        assert r["plant_payload_kg"]==.25
        req=lambda row: np.array(row["rows"][0]["command"]["requested_nm"])
        np.testing.assert_allclose(req(r),req(controls[(key[0],0.)])+key[1]/.25*(req(controls[(key[0],.25)])-req(controls[(key[0],0.)])),atol=1e-12)
        assert r["pass_ticks"]==sum(s["target_error_m"]<=.005 for s in r["rows"])
        assert case["peak_applied_nm"]<=10
    assert keys=={(hz,m) for hz in (200,400) for m in (0.,.125,.25,.375,.5)}
