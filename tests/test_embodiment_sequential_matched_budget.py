import hashlib
import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_sequential_matched_budget as study

ARCHIVE = study.DECISION_PATH.with_name("embodiment-sequential-matched-budget-v1.json")


def test_registered_lessons_on_nominal_geometry():
    report = json.loads(ARCHIVE.read_bytes())
    arm = study.source.panel.prior._changed_forearm_length(study.source.panel.prior.build_arm(), 0.)
    lessons = report["added_training_records"]
    for row, posture, delta in zip(lessons, study.paired.parent.TRAIN_POSES,
                                   study.paired.parent.TRAIN_DELTAS, strict=True):
        assert row["split"] == "train" and tuple(row["q_rad"]) == posture
        tool = forward_kinematics(arm, posture).tool_position()
        np.testing.assert_array_equal(tool, row["tool_xyz"])
        target = tool + delta
        np.testing.assert_array_equal(target, row["goal_xyz"])
        np.testing.assert_array_equal(study.source.bc.teacher()["gain"]*(target-tool), row["action_m"])
    study.paired.check_split(study.paired.ROUTES, {tuple(r["goal_xyz"]) for r in lessons})


def test_frozen_controls_and_budget():
    prior = study.paired.bundle.pinned(study.DECISION_PATH, study.DECISION_SHA)
    report = json.loads(ARCHIVE.read_bytes())
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == "71c88842121acfaa961a84111c200acb47a166d488f5081e0a9ff5a2b87ba9cf"
    assert report["cells"][:3] == [c for c in prior["cells"] if c["status"]=="evaluated"]
    assert report["model_sha256"] == study.source.digest(report["model"])
    assert report["model"]["parent_model_sha256"] == report["cells"][2]["model_sha256"]
    assert {(c["design"], c["training_samples"]) for c in report["cells"]} == {
        (d,n) for d in ("short","nominal") for n in (20,28)}
    assert report["routes_sha256"] == prior["routes_sha256"]
    assert report["protocol"] == prior["protocol"]


def test_gate_decisions_and_score():
    report = json.loads(ARCHIVE.read_bytes())
    runs = report["nominal_augmented_runs"]
    score = study.choice.summarize(runs, report["protocol"])
    assert score["rows"] == report["cells"][-1]["rows"]
    assert score["eligible"] == report["cells"][-1]["eligible"]
    for route in runs:
        for row in route["rows"]:
            if row["request"] is None:
                assert row["status"] == "blocked_by_prior_waypoint"
                continue
            assert study.source.issue(report["model"], row["request"], report["model"]["design_sha256"]) == row["gate"]
            assert (np.subtract(row["request"]["goal_xyz"],row["request"]["tool_xyz"]).tolist()
                    not in report["model"]["support"])
