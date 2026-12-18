import json
import numpy as np
import pytest
from projects.manipulator import embodiment_path_replay as model


@pytest.fixture(scope="module")
def cases():
    return model.study()["cases"]


def test_completion_and_time_step_effect(cases):
    for case in cases:
        coarse, _, fine, _ = case["runs"]
        for run in (coarse,fine):
            assert run["status"] == "completed"
            assert run["elapsed_s"] == 2.
            assert sum(run["clip_steps"]) == 0
            assert 4e-5 < run["errors"]["interpolation"]["peak_position_m"] < 5e-5
        assert fine["errors"]["tracking"]["rms_position_m"] < coarse["errors"]["tracking"]["rms_position_m"]


def test_saturation_retains_failed_state(cases):
    for case in cases:
        for run in case["runs"][1::2]:
            assert run["first_clip_s"][1] == 0.
            assert run["peak_requested_nm"][1] > 2.
            assert run["status"] == "sampled_joint_travel_violation"
            assert run["stop_joints"]
            assert 0 < run["elapsed_s"] < 2.
            assert run["evaluated_steps"] < run["scheduled_steps"]
            assert run["errors"]["tracking"]["peak_position_m"] > .01


def test_interpolation_is_separate_from_servo_error():
    arm = next(model.frozen_arms())[2]
    q = np.zeros(6)
    target = dict(position_base_m=[0.,0.,0.],rotation_base=np.eye(3))
    errors = model.errors(arm,q,q,target)
    assert errors["tracking"] == pytest.approx([0.,0.])
    assert errors["total"] == pytest.approx(errors["interpolation"])
    assert errors["total"][0] > .1
