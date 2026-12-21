import json
import pytest
from projects.manipulator import embodiment_behavior_clone_combined_hold as m


def test_window_requires_all_bounding_observations_and_both_channels():
    poses=[dict(position_error_m=.0005,tcp_speed_m_s=.001) for _ in range(15)]
    commands=[dict(channel_residual_nm=[-.001,.001]) for _ in range(14)]
    assert m.windows(poses,commands,.001)["combined"]==12
    poses[0]["position_error_m"]+=1e-10
    commands[1]["channel_residual_nm"][1]+=.0001
    assert m.windows(poses,commands,.001)==dict(kinematic=13,command=14,combined=14)
    with pytest.raises(ValueError):
        m.windows(poses,commands[:-1],.001)


@pytest.mark.parametrize("mode",["matched","stale"])
def test_complete_hold_and_archived_stop(mode):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-combined-hold-v1.json").read_text())
    m.fb.bc.verify(d)
    src=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    case=d["cases"][mode]
    assert len(case["poses"])==73 and len(case["commands"])==72
    assert case["first_end_ticks"]==m.windows(case["poses"],case["commands"],.001)
    old=src["cases"][mode]
    assert case["original_stop_tick"]==old["end_tick_exclusive"] and case["original_hold_status"]==old["hold_status"]
    assert case["sensor_readings"] is None
    for row in old["samples"]:
        assert case["commands"][row["tick"]]["channel_residual_nm"]==row["applied_minus_static_nm"][1:3]
