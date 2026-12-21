import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_calibration_signal as m


@pytest.mark.parametrize("mode",["matched","stale"])
def test_time_and_pose_matched_evidence(mode):
    data=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibration-signal-v1.json").read_text())
    m.fb.bc.verify(data)
    src=m.fb.dynamics.load(m.SOURCE,data["source_sha256"])
    row=data["cases"][mode]
    assert row["actual_pose_pair_q_rad"][1]==src["cases"][mode]["final"]["q_rad"]
    assert row["eligible"]==src["cases"][mode]["verification"]["eligible"]==(mode=="matched")
    assert row["static_sensor_reading"] is None
    assert min(r["minimum_ambiguous_nm"] for r in row["actual_static_thresholds"].values())>data["registered_sensor_error_nm"]
    site=row["last_issued"]
    assert site["tick"]+1==row["final_tick"]
    assert site["q_rad"]!=row["actual_pose_pair_q_rad"][1]
    assert np.array_equal(site["applied_nm"],np.clip(site["requested_nm"],-10,10))
    assert np.array_equal(site["applied_minus_static_nm"],np.subtract(site["applied_nm"],site["plant_static_at_issue_nm"]))
    assert np.array_equal(site["channel_difference_nm"],np.array(site["applied_minus_static_nm"])[[1,2]])
