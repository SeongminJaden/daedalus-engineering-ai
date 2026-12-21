import json
import math

import pytest

from projects.manipulator import embodiment_behavior_clone_starts as mod


def test_start_states_and_three_transition_clocks():
    report = mod.study()
    archived = json.loads((mod.bc.ROOT/"embodiment-behavior-clone-starts-v1.json").read_text())
    assert len(report["rows"]) == len({r["pair_id"] for r in report["rows"]}) == 4
    for row, ref in zip(report["rows"],archived["rows"],strict=True):
        assert row["pair_id"] == ref["pair_id"] and row["start_pass"]
        assert row["start_residual_m"] <= mod.START_TOL_M
        for name, score in row["policies"].items():
            assert score["original_approach"]["site_count"] == 1
            assert score["original_transitions"]["site_count"] == 3
            trial = score["matched_transitions"]
            assert [s["time_s"] for s in trial["samples"]] == [.5,1,1.5]
            assert trial["goal_rms_m"] == pytest.approx(ref["policies"][name]["matched_transitions"]["goal_rms_m"],abs=1e-10)
        teacher_delta = row["policies"]["teacher"]["matched_transitions"]["samples"][0]["action_m"]
        assert math.dist(teacher_delta,[g-x for g,x in zip(row["goals_base_m"][1],row["start_base_m"])]) < 1e-14


def test_unreachable_setup_retained_and_reserved_tasks_rejected():
    task = next(mod.bc.tasks("development"))
    task["xyz_m"][0] = [100., 0., 0.]
    old = dict(pair_id="test", design_sha256="test", forearm_change_m=0.,
               teacher={"samples":[dict(time_s=i*.5,goal_error_m=1.,passes=False) for i in range(4)]})
    row = mod.paired(mod.bc.build_arm(),task,{"teacher":None},old)
    assert not row["start_pass"] and not row["policies"]["teacher"]["success"]
    assert row["policies"]["teacher"]["matched_transitions"] is None
    with pytest.raises(ValueError,match="development"):
        mod.paired(None,dict(task,split="held_out"),{},old)
