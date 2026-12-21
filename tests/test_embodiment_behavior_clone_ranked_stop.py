import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_behavior_clone_ranked_stop as model


def archive():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-ranked-stop-v1.json"
    return json.loads(path.read_text())


def test_same_reference_and_common_controller():
    j = archive()
    ticks,(start,target),n = model.protocol()
    assert ticks == [0,36,72] and n == j["leg_ticks"] == 51
    assert j["payload_kg"] == .25 and j["payload_center_tool_m"] == [0,0,0]
    assert j["leg_duration_s"] == 51/48
    for row in j["cases"].values():
        assert row["motion"]["termination"] == "complete"
        assert row["motion"]["control_tick_q_rad"][0] == start.tolist()
        assert row["motion"]["control_tick_q_rad"][-1] == row["arrival"]["q_rad"]
        assert len(row["motion"]["trace"]) == 52
        assert row["hold"]["control_tick_q_rad"][0] == row["arrival"]["q_rad"]
        assert row["hold"]["control_tick_q_rad"][-1] == row["final"]["q_rad"]
    assert target.tolist() == j["target_q_rad"]
    a,b = j["cases"].values()
    assert a["controller_sha256"] == b["controller_sha256"]
    assert a["plant_sha256"] != b["plant_sha256"]


def test_reconstruct_dwell_and_clearance():
    j = archive()
    for row in j["cases"].values():
        hold = row["hold"]
        assert model.mid.access.loaded.settle.rule.dwell(hold["trace"]) == hold["dwell"]
        assert row["release_eligible"] == hold["dwell"]["ever_qualified"]
        assert np.isclose(row["final"]["tcp_speed_m_s"],hold["trace"][-1]["speed_m_s"])
        for stage in (row["motion"],hold):
            assert bool(stage["clipped_updates"]) == (stage["requested_headroom_nm"] < 0)
            assert stage["clearance"]["sample_count"] == len(stage["trace"])


def test_stop_failure_survives_low_terminal_speed():
    for row in archive()["cases"].values():
        assert row["hold"]["termination"] == "budget_exhausted"
        assert len(row["hold"]["trace"]) == 73 and not row["release_eligible"]
        assert row["final"]["position_error_m"] > .0035
        assert row["final"]["tcp_speed_m_s"] < .00001
        for stage in (row["motion"],row["hold"]):
            assert stage["clipped_updates"] == 0 and stage["clearance"]["observed_sampled_pass"]
