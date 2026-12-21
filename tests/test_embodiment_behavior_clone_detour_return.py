import json
from pathlib import Path
import numpy as np

from projects.manipulator import embodiment_behavior_clone_detour_return as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-return-v1.json").read_text())


def test_nominal_detour_and_recorded_nonzero_handoff():
    j=archive()
    prior=model.hold.fb.dynamics.load(*model.SOURCE)
    start,target,n=model.protocol()
    assert n==j["leg_updates"]==25 and j["leg_duration_s"]==25/48
    np.testing.assert_allclose(np.rad2deg(target-start),[0,0,0,-5,0,0],atol=1e-12)
    outbound_start, outbound_target, outbound_n = model.outbound.protocol()
    np.testing.assert_array_equal(start, outbound_target)
    np.testing.assert_array_equal(target, outbound_start)
    assert outbound_n == n
    for wall,r in j["cases"].items():
        prev=(model.hold.fb.dynamics.load(*model.extension.SOURCE)["cases"]["2mm"]
              if wall=="2mm" else prior["extended_3mm"])
        assert r["release_tick"]==prev["first_end_ticks"]["combined"]
        assert r["initial_state"]==prev["release_state"] and np.linalg.norm(r["initial_state"]["v_rad_s"])>0
        assert r["frozen_integral_rad_s2"]==prev["commands"][-1]["integral_rad_s2"]
        assert r["applied_commands_nm"][0]==r["first_motion_applied_nm"]
        assert np.isclose(r["max_handoff_torque_change_nm"],max(abs(np.subtract(r["first_motion_applied_nm"],prev["commands"][-1]["applied_nm"]))))


def test_tracking_clearance_torque_and_travel():
    j=archive()
    for r in j["cases"].values():
        motion=r["motion"]
        assert r["status"]=="complete" and motion["failure"] is None
        assert r["control_tick_travel_margin_rad"]>0
        assert len(r["applied_commands_nm"])==25 and len(motion["trace"])==26
        assert motion["clipped_updates"]==0 and np.isclose(motion["requested_headroom_nm"],10-np.max(np.abs(r["applied_commands_nm"])))
        assert motion["clearance"]["observed_sampled_pass"]
        assert motion["control_tick_q_rad"][-1]==r["arrival"]["q_rad"]
        assert np.isclose(r["arrival"]["position_error_m"],motion["trace"][-1]["position_norm_m"])
        assert np.isclose(r["arrival"]["tcp_speed_m_s"],motion["trace"][-1]["speed_m_s"])
        np.testing.assert_allclose(r["arrival_joint_error_rad"],np.subtract(r["arrival"]["q_rad"],j["target_q_rad"]))
