import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_ranked_hold as model


def result():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-ranked-hold-v1.json"
    return json.loads(path.read_text())


def test_predecessor_continuity_and_applied_commands():
    j = result()
    prior = model.fb.dynamics.load(*model.SOURCE)
    target = np.array(prior["target_q_rad"])
    for wall,row in j["cases"].items():
        assert row["prior_hold_status"] == "budget_exhausted"
        assert row["poses"][0]["q_rad"]==prior["cases"][wall]["arrival"]["q_rad"]
        assert row["poses"][0]["v_rad_s"]==prior["cases"][wall]["arrival"]["v_rad_s"]
        assert [len(row[k]) for k in ("poses","commands")]==[73,72]
        assert row["failure"] is None
        feedback=np.zeros_like(target)
        for p,c in zip(row["poses"][:-1],row["commands"],strict=True):
            feedback=np.clip(feedback+(target-p["q_rad"])*48/48,-3,3)
            np.testing.assert_allclose(feedback,c["integral_rad_s2"],rtol=0,atol=1e-12)
            np.testing.assert_allclose(np.clip(c["requested_nm"],-10,10),c["applied_nm"])
            residual=np.subtract(c["applied_nm"],c["static_nm"])[1:3]
            np.testing.assert_allclose(residual,c["channel_residual_nm"])
        assert row["clipped_updates"]==0 and row["min_joint_travel_margin_rad"]>=0
        assert row["clearance"]["observed_sampled_pass"]
        assert row["sensor_readings"] is None


def test_dwell_windows():
    for row in result()["cases"].values():
        assert row["first_end_ticks"]==model.combined.windows(row["poses"],row["commands"],.001)
        assert all(tick is None for tick in row["first_end_ticks"].values())
        assert row["poses"][-1]["tcp_speed_m_s"] > .001
        assert row["integral_cap_updates"] > 0
