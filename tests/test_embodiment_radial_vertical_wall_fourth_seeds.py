import json

import numpy as np

from projects.manipulator import embodiment_radial_vertical_wall_fourth_seeds as study


def archived():
    return json.loads(study.ARCHIVE.read_bytes())


def test_byte_reproduction():
    data = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert study.ARCHIVE.read_bytes() == (data + "\n").encode()


def test_carried_control_and_registered_roster():
    report = archived()
    parent = json.loads(study.suffix.ARCHIVE.read_bytes())
    placement = json.loads(study.prefix.second.first.ARCHIVE.read_bytes())
    control = parent["rows"][0]
    assert report["handoff"] == parent["handoff"]
    assert report["decision"] == control["decision"]
    assert report["request"] == control["request"]
    rows = report["result"]["seeds"]
    assert [r["seed_rad"] for r in rows] == [report["handoff"]["q_rad"]] + [
        r["seed_rad"] for r in placement["starts"]
    ]
    assert {k: rows[0][k] for k in control["ik"]} == control["ik"]
    assert [r["name"] for r in rows if not r["checks"]["clearance"]] == [
        "carried_q", "original", "wrist_pitch_plus"
    ]
    for row in (rows[2], rows[4]):
        samples = row["path"]["samples"]
        expected = np.linspace(report["handoff"]["q_rad"], row["ik"]["retarget_q_rad"], 17)
        np.testing.assert_allclose([s["q_rad"] for s in samples], expected, atol=1e-12, rtol=0)
        assert all(s["pair_count"] == 10 for s in samples)
    assert all(all(s["checks"].values()) for s in rows[2]["path"]["samples"])
    assert [s["index"] for s in rows[4]["path"]["samples"] if s["load"]["stress_pa"] > 1e5] == list(range(5, 13))


def test_dynamic_failure_blocks_successors():
    report = archived()
    result = report["result"]
    run = result["run"]
    assert result["selected"] == "wrist_pitch_minus"
    assert result["status"] == "failed" and not run["passes"]
    assert len(run["trace"]) == 41
    for key in ("q_rad", "qd_rad_s", "reference_q_rad"):
        assert run["trace"][0][key] == report["handoff"][key]
    assert run["trace"][-1]["task_error_m"] > report["limits"]["goal_limit_m"]
    assert {k for k,v in run["checks"].items() if not v} == {"stress_pa", "tracking"}
    assert run["metrics"]["clips"] == 0 and run["min_gap_mm"] > 0
    assert report["deadline_s"] - report["start_s"] == report["ticks"] / report["control_hz"]
    assert report["successor_runs"] == []
