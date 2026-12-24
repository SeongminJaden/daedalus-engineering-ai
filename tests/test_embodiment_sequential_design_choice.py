from copy import deepcopy
import hashlib
import json

import pytest
from projects.manipulator import embodiment_sequential_design_choice as screen

ARCHIVE = screen.SHORT_PATH.with_name("embodiment-sequential-design-choice-v1.json")


def test_design_and_budget_pairing():
    raw = ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "e431fbb9866c36ae18886df64b288b42e9a7eaba434cb8db91c9e361e9d58a3b"
    report = json.loads(raw)
    assert report["eligible_equal_budget_designs"] == []
    assert report["eligible_pairs"] == [["short","augmented"]]
    cells = {(c["design"],c["method"]):c for c in report["cells"]}
    for name, delta in (("nominal",0),("short",-.02)):
        arm = screen.source.panel.prior._changed_forearm_length(screen.source.panel.prior.build_arm(),delta)
        c = cells[name,"original"]
        assert c["design_sha256"] == screen.source.digest(arm.model_dump(mode="json"))
        assert c["training_samples"] == 20 and c["eligible"] is False
        assert [r["status"] for r in c["rows"]] == ["abstained","blocked_by_prior_waypoint"] * 2
        assert all(r["stress_pa"] is None for r in c["rows"])
    assert cells["nominal","augmented"]["eligible"] is None
    assert cells["short","augmented"]["training_samples"] == 28


def test_recompute_parent_decision_and_refuse_missing_goals():
    parent = screen.paired.bundle.pinned(screen.SHORT_PATH, screen.SHORT_SHA)
    cases = [c for c in parent["cases"] if c["method"]=="augmented"]
    result = screen.summarize(cases,parent["protocol"])
    row = max(result["rows"], key=lambda r:r["stress_pa"])
    assert result["eligible"]
    limits = dict(parent["protocol"],stress_limit_pa=row["stress_pa"])
    assert screen.summarize(cases,limits)["eligible"]
    limits["stress_limit_pa"] -= .00001
    assert not screen.summarize(cases,limits)["eligible"]
    missing = deepcopy(cases)
    missing[0]["rows"][0]["beam"]["peaks"].pop("stress_pa")
    assert not screen.summarize(missing,parent["protocol"])["eligible"]
    with pytest.raises(ValueError,match="roster"):
        screen.summarize(cases[:1],limits)


def test_actual_nominal_observations():
    from core.assembly import forward_kinematics
    report = json.loads(ARCHIVE.read_bytes())
    arm = screen.source.panel.prior.build_arm()
    expected = forward_kinematics(arm,report["seed_q_rad"]).tool_position().tolist()
    cell = next(c for c in report["cells"] if c["design"]=="nominal" and c["method"]=="original")
    for row in cell["rows"][::2]:
        assert row["request"]["tool_xyz"] == expected
        assert row["request"]["goal_xyz"] == row["goal_m"]
        assert row["gate"]["distance_m"] > 0 and row["gate"]["command_m"] is None
