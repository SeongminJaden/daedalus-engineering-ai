import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_release_selection as m


@pytest.mark.parametrize("wall",[2,3])
def test_blind_synthetic_selection_and_separate_commands(wall):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-release-selection-v1.json").read_text())
    m.fb.bc.verify(d)
    old=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])["cases"][f"{wall}mm"]
    r=d["cases"][f"{wall}mm"]
    assert r["actual_pose_pair_q_rad"][1]==old["final"]["q_rad"]
    assert r["actual_pose_pair_q_rad"][0]==d["cases"]["2mm"]["actual_pose_pair_q_rad"][0]
    assert r["static_selection"]["selected_wall_mm"]==wall
    assert len(r["corner_decisions"])==16 and all(c["selected_wall_mm"]==wall for c in r["corner_decisions"])
    assert r["first_ambiguity_bound_nm"]>d["per_reading_bound_nm"]
    assert r["sensor_readings"] is None
    commands=r["command_window"]
    stop=old["trace"][-1]["tick"]
    assert [c["tick"] for c in commands]==list(range(stop-12,stop))
    residual=np.array([c["applied_nm"] for c in commands])-np.array([c["static_nm"] for c in commands])
    assert np.array_equal(residual,[c["residual_nm"] for c in commands])
    assert r["peak_command_residual_nm"]==np.max(abs(residual),axis=0).tolist()
    assert r["command_window_within_reference"]==bool(np.max(abs(residual))<=d["per_reading_bound_nm"])
