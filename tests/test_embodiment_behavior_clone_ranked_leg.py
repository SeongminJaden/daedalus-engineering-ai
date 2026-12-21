import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_ranked_leg as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-ranked-leg-v1.json").read_text())


def test_matched_handoff_and_route():
    j=archive()
    src=model.hold.fb.dynamics.load(*model.SOURCE)
    start,target,n=model.protocol()
    assert j["start_q_rad"]==start.tolist() and j["target_q_rad"]==target.tolist()
    assert j["leg_updates"]==n and j["reference_ticks"]==[36,72]
    for name,row in j["cases"].items():
        old=src["cases"][name]
        assert row["release_tick"]==old["first_end_ticks"]["combined"]
        assert row["initial_state"]==old["release_state"]
        assert np.linalg.norm(row["initial_state"]["v_rad_s"])>0
        assert row["frozen_integral_rad_s2"]==old["commands"][-1]["integral_rad_s2"]
        assert row["last_hold_applied_nm"]==old["commands"][-1]["applied_nm"]
        assert np.isclose(row["max_handoff_torque_change_nm"],
                          max(abs(np.subtract(row["first_motion_applied_nm"],row["last_hold_applied_nm"]))))


def test_recorded_motion_and_arrival():
    j=archive()
    for row in j["cases"].values():
        motion=row["motion"]
        assert row["status"]=="complete" and motion["failure"] is None
        assert motion["control_tick_q_rad"][0]==row["initial_state"]["q_rad"]
        assert motion["control_tick_q_rad"][-1]==row["arrival"]["q_rad"]
        errs=np.array([v["position_norm_m"] for v in motion["trace"]])
        assert len(errs)==j["leg_updates"]+1
        assert np.isclose(row["peak_tracking_error_m"],errs.max())
        assert np.isclose(row["arrival"]["position_error_m"],errs[-1])
        assert np.isclose(motion["tracking_rms_m"],np.sqrt(np.mean(errs**2)))
        assert motion["clearance"]["observed_sampled_pass"]
