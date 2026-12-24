import hashlib
import json
from pathlib import Path

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_sequential_route_holdout as study

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-sequential-route-holdout-v1.json"


def test_split_controls():
    study.check_split(study.ROUTES, set())
    with pytest.raises(ValueError):
        study.check_split(study.ROUTES, {study.ROUTES["raise_and_return"][0]})
    with pytest.raises(ValueError):
        study.check_split({"duplicate": [(0,0,0), (0,0,0)]}, set())


def test_archive_identity_and_paired_starts():
    data = json.loads(ARCHIVE.read_bytes())
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == "5ef820d86c16b4f8b809fa055ab1c8fca2f37eae26386169ae6531c67d8a39a2"
    assert data["bundle_sha256"] == study.bundle.BUNDLE_SHA
    assert data["routes_sha256"] == study.source.digest(study.ROUTES)
    for name, goals in study.ROUTES.items():
        pair = [case for case in data["cases"] if case["route"] == name]
        assert [case["method"] for case in pair] == ["original","augmented"]
        for case in pair:
            assert [tuple(r["goal_m"]) for r in case["rows"]] == list(goals)
            assert [r["deadline_s"] for r in case["rows"]] == [.625,1.25]
            assert case["rows"][0]["start_q_rad"] == data["seed_q_rad"]
        assert pair[0]["rows"][0]["request"] == pair[1]["rows"][0]["request"]


def test_exact_policy_and_state_carry_or_abort():
    policy = study.bundle.FrozenPolicy()
    arm = study.source.panel.prior._changed_forearm_length(study.source.panel.prior.build_arm(), -.02)
    data = json.loads(ARCHIVE.read_bytes())
    for case in data["cases"]:
        first, second = case["rows"]
        if first["status"] == "pass":
            assert second["start_q_rad"] == first["end_q_rad"]
            assert second["start_qd_rad_s"] == first["end_qd_rad_s"]
        else:
            assert second["status"] == "blocked_by_prior_waypoint"
            assert all(second[key] is None for key in ("request","gate","ik","beam","run"))
        for row in case["rows"]:
            if row["request"] is None:
                continue
            tool = forward_kinematics(arm, row["start_q_rad"]).tool_position().tolist()
            assert tool == row["request"]["tool_xyz"]
            if case["method"] == "augmented":
                assert policy.issue(policy.design_sha256, tool, row["goal_m"]) == row["gate"]
            if row["status"] == "abstained":
                assert row["gate"]["command_m"] is None and row["run"] is None
