import hashlib
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_residual_morphology as study


def test_lineage_and_exact_short_control():
    result = json.loads(study.ARCHIVE.read_bytes())
    for name, digest in result["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent / name).read_bytes()).hexdigest() == digest
    short = json.loads(study.seq.ARCHIVE.read_bytes())
    assert result["cases"]["short"]["rows"] == short["branches"]["adapted"]["rows"]
    assert result["task"] == short["task"] and result["task"]["split"] == "held_out"
    assert result["cases"]["nominal"]["design_sha256"] != short["design_sha256"]


def test_roster_matches_seeds_and_reconstructs_goals():
    result = json.loads(study.ARCHIVE.read_bytes())
    cases = result["cases"]
    assert [(r["name"], r["seed_rad"]) for r in cases["nominal"]["starts"]] == [
        (r["name"], r["seed_rad"]) for r in cases["short"]["starts"]]
    for case in cases.values():
        arm = study.bc._changed_forearm_length(study.bc.build_arm(), case["forearm_change_m"])
        assert study.bc._digest(arm.model_dump(mode="json")) == case["design_sha256"]
        for row in case["starts"]:
            if row["stock"] is None:
                assert not row["passes"]
                continue
            assert len(row["stock"]) == 10
            assert row["passes"] == all(row["checks"].values())
            q = row["ik"]["retarget_q_rad"]
            assert math.dist(forward_kinematics(arm, q).tool_position(), result["task"]["xyz_m"][0]) <= row["ik"]["position_tolerance_m"]
        selected = study.seq.roster.seeds.select(case["starts"])
        assert selected == case["selected"]
        if selected is not None:
            run = case["rows"][0]
            q = next(s["ik"]["retarget_q_rad"] for s in case["starts"] if s["name"] == selected)
            assert run["request"]["tool_xyz"] == pytest.approx(forward_kinematics(arm, q).tool_position())
            study.seq.verify(case["rows"], run, result["task"]["xyz_m"])
            for r in case["rows"]:
                if r["run"]:
                    tcp = forward_kinematics(arm, r["run"]["final"]["q_rad"]).tool_position()
                    assert math.dist(tcp, r["goal_m"]) == pytest.approx(r["run"]["metrics"]["error_m"])


def test_reject_before_policy_or_simulator(monkeypatch):
    def unexpected(*args):
        pytest.fail("Unqualified initialization dispatched a policy request")
    monkeypatch.setattr(study.prior, "branch", unexpected)
    report = json.loads(study.ARCHIVE.read_bytes())
    rows = study.execute(None, None, report["task"], [{"passes": False}], None)
    assert len(rows) == 3
    assert all(r["status"] == "blocked_by_initialization" and r["request"] is None and r["run"] is None for r in rows)
