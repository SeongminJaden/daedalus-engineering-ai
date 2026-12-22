import json
import numpy as np
import pytest
from projects.manipulator import embodiment_development_approach as model


def test_archived_targets_and_timing_limits():
    path=model.aligned.DATA/"embodiment-development-approach-v1.json"
    archive=json.loads(path.read_text())
    parent=model.load(*model.SOURCE)
    assert archive.pop("content_sha256")==model.aligned._digest(archive)
    t=archive["duration_s"]
    assert t-.05 < max(r["required_duration_s"] for r in archive["cases"]) <= t
    for row,c in zip(archive["cases"],parent["cases"]):
        screen=row["screen"]
        assert screen["start_q_rad"]==list(model.aligned.SEED)
        assert screen["end_q_rad"]==c["rollout"][0]["q_rad"]
        assert row["peak_speed_rad_s"]<=1 and row["peak_acceleration_rad_s2"]<=8
        arm=model.aligned._changed_forearm_length(model.aligned.build_arm(),row["forearm_change_m"])
        reproduced=model.transition.assess(arm,np.array(screen["start_q_rad"]),np.array(screen["end_q_rad"]),duration=t,intervals=archive["sample_count"]-1)
        assert screen==reproduced
        assert row["approach_passes"]==screen["passes_primary"]
        assert row["goal_error_m"]<1e-6


def test_invalid_time_scaling():
    with pytest.raises(ValueError):
        model.transition.assess(None,None,None,duration=0)
