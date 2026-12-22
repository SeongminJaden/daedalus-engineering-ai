import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_composite_replay as model


def test_paired_outputs_and_reconstructed_original():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-replay-v1.json"
    doc=json.loads(path.read_text())
    archive=model.leg.hold.fb.dynamics.load(*model.CONTROL)["cases"]["2mm"]["275"]["motion"]
    original,candidate=(doc["cases"][k] for k in ("original","composite"))
    assert original["motion"]==archive["motion"] and original["actual_final"]==archive["arrival"]
    for row in (original,candidate):
        m=row["motion"]
        assert m["control_tick_q_rad"][0]==doc["initial_state"]["q_rad"]
        assert row["applied_commands_nm"][0]==archive["first_motion_applied_nm"]
        assert np.max(abs(np.asarray(row["applied_commands_nm"])))<=10
        assert m["tracking_rms_m"]==pytest.approx(np.mean([p["position_norm_m"]**2 for p in m["trace"]])**.5)
        if m["termination"]=="complete":
            assert len(m["trace"])==26 and len(row["applied_commands_nm"])==25
        else:
            assert m["failure"] is not None
    assert candidate["motion"]["control_tick_q_rad"][1]!=original["motion"]["control_tick_q_rad"][1]
