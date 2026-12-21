import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_wrist_extension as model


def records():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-wrist-extension-v1.json"
    return json.loads(path.read_text()),model.hold.fb.dynamics.load(*model.SOURCE)


def test_no_reset_and_global_clock():
    j,src=records()
    target=np.array(model.hold.fb.dynamics.load(*model.hold.SOURCE)["target_q_rad"])
    for name,row in j["cases"].items():
        old=src["cases"][name]
        assert row["initial_state"]==old["last_state"]
        assert row["carried_integral_rad_s2"]==old["commands"][-1]["integral_rad_s2"]
        assert row["original_status"]=="budget_exhausted" and row["original_end_ticks"]["combined"] is None
        caps=np.array(src["caps_rad_s2"])
        first_acc=np.clip(np.array(row["carried_integral_rad_s2"])+target-row["initial_state"]["q_rad"],-caps,caps)
        np.testing.assert_allclose(first_acc,row["commands"][0]["integral_rad_s2"],atol=1e-13)
        assert [c["tick"] for c in row["commands"]]==list(range(72,72+len(row["commands"])))
        assert [p["tick"] for p in row["poses"]]==list(range(73,73+len(row["commands"])))
        assert len(row["commands"])<=48


def test_independent_cross_boundary_windows_and_release():
    j,src=records()
    for name,row in j["cases"].items():
        old=src["cases"][name]
        poses=old["poses"]+row["poses"]
        commands=old["commands"]+row["commands"]
        first=dict(kinematic=None,command=None,combined=None)
        for end in range(12,len(poses)):
            motion=all(p["position_error_m"]<=.0005 and p["tcp_speed_m_s"]<=.001 for p in poses[end-12:end+1])
            torque=all(max(np.abs(c["channel_residual_nm"]))<=.001 for c in commands[end-12:end])
            for key,ok in (("kinematic",motion),("command",torque),("combined",motion and torque)):
                if ok and first[key] is None:
                    first[key]=end
        assert row["first_end_ticks"]==first
        assert row["clearance"]["observed_sampled_pass"] and row["min_joint_travel_margin_rad"]>0
        assert row["clipped_updates"]==0 and row["failure"] is None
        assert row["release_eligible"]==(first["combined"] is not None)
        if row["release_eligible"]:
            assert poses[-1]["tick"]==first["combined"]
            assert row["release_state"]==row["final_state"]
