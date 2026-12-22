import json
import pytest
from projects.manipulator import embodiment_development_aligned as model


def test_aligned_start_reproduces_frozen_study_separating_path_and_terminal():
    archive = json.loads((model.DATA/"embodiment-development-aligned-v1.json").read_text())
    assert model.study()["content_sha256"] == archive.pop("content_sha256") == model._digest(archive)
    for case in archive["cases"]:
        rows = case["rollout"]
        assert rows[0]["goal_error_m"] < 1e-6 and rows[0]["qd_rad_s"] == [0.]*6
        assert len(rows) == 28 and sum(r["goal_error_m"]<=.005 for r in rows) == 28
        assert case["aligned"]["terminal_passes"] and case["aligned"]["full_sampled_path_passes"]
        assert not case["baseline"]["full_sampled_path_passes"]
        assert len([d for d in case["dynamics"] if d["dynamic_passes"]]) == 26
        assert len([d for d in case["dynamics"] if d["dynamic_passes"] is None]) == 2


def test_out_of_travel_initial_state_rejected():
    with pytest.raises(ValueError,match="initial joint"):
        next(model.rollout_rows(model.DATA/"embodiment-policy-v1.json",model.DATA/"embodiment-demo-development-v1.json",
                                initial_q_rad=[100.]*6))
