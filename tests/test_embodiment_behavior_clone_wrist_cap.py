import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_wrist_cap as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/
        "docs/physical_ai/embodiment-behavior-clone-wrist-cap-v1.json").read_text())


def test_paired_change_occurs_only_at_old_wrist_cap():
    j=archive()
    prior=model.hold.fb.dynamics.load(*model.static.SOURCE)
    target=np.array(model.hold.fb.dynamics.load(*model.hold.SOURCE)["target_q_rad"])
    assert j["caps_rad_s2"]==[3,3,3,3,5,3]
    for name,row in j["cases"].items():
        old=prior["cases"][name]
        i=row["first_changed_command_tick"]
        assert i>0 and row["arrival"]==old["arrival"]
        assert row["commands"][:i]==old["commands"][:i]
        assert row["poses"][:i+1]==old["poses"][:i+1]
        assert abs(old["commands"][i]["integral_rad_s2"][4])==3
        acc=np.zeros(6)
        for cmd,pose in zip(row["commands"],row["poses"][:-1],strict=True):
            acc=np.clip(acc+(target-pose["q_rad"]),-np.array(j["caps_rad_s2"]),j["caps_rad_s2"])
            np.testing.assert_allclose(acc,cmd["integral_rad_s2"],atol=1e-13)
        assert len(row["commands"])==j["deadline_ticks"]==72


def test_windows_and_limits():
    j=archive()
    for row in j["cases"].values():
        assert row["first_end_ticks"]==model.hold.combined.windows(row["poses"],row["commands"],.001)
        assert row["failure"] is None and row["clearance"]["observed_sampled_pass"]
        assert row["min_joint_travel_margin_rad"]>=0 and row["clipped_updates"]==0
        residual=np.array([np.subtract(c["applied_nm"],c["static_nm"])[1:3] for c in row["commands"]])
        np.testing.assert_allclose(abs(residual[-12:]).max(axis=0),row["final_window_peak_residual_nm"])


def test_terminal_motion_pass_is_shorter_than_required_window():
    for wall,row in archive()["cases"].items():
        assert row["first_end_ticks"]==dict(kinematic=None,command={"2mm":41,"3mm":38}[wall],combined=None)
        assert row["poses"][-1]["position_error_m"]<=.0005 and row["poses"][-1]["tcp_speed_m_s"]<=.001
        assert row["integral_cap_updates"]==0
