import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_damped_return as model


def test_refactored_original_reproduces_archive():
    assert model.leg.study()==model.leg.hold.fb.dynamics.load(*model.BASELINE)


def test_updated_return_handoff_and_arrival():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-damped-return-v1.json"
    result=json.loads(p.read_text())
    src=model.leg.hold.fb.dynamics.load(*model.SOURCE)
    assert result["moving_damping_s1"]==12 and result["first_hold_damping_s1"]==13.2
    for name,row in result["cases"].items():
        parent=src["cases"][name]
        assert row["initial_state"]==parent["release_state"] and row["release_tick"]==parent["first_end_ticks"]["combined"]
        assert row["frozen_integral_rad_s2"]==parent["final_integral_rad_s2"]
        assert row["last_hold_applied_nm"]==parent["commands"][-1]["applied_nm"]
        assert row["max_handoff_torque_change_nm"]==max(abs(np.subtract(row["applied_commands_nm"][0],row["last_hold_applied_nm"])))
        m=row["motion"]
        assert len(m["trace"])==26 and len(row["applied_commands_nm"])==25 and m["clipped_updates"]==0
        assert row["status"]=="complete" and m["clearance"]["observed_sampled_pass"] and row["control_tick_travel_margin_rad"]>0
        assert row["arrival"]["q_rad"]==m["control_tick_q_rad"][-1]
        assert row["arrival"]["tcp_speed_m_s"]==m["trace"][-1]["speed_m_s"]
