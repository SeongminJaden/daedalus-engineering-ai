import json
import math

import numpy as np
from projects.manipulator import embodiment_development_policy_loaded_replay as study


def test_signed_clip_and_unreached_deadline():
    c = study.command(np.array([-11.,-10.,0.,10.,11.,5.]))
    assert c["clipped_joints"] == [1,5]
    assert c["applied_nm"] == [-10.,-10.,0.,10.,10.,5.]
    goals = [[0.,0.,0.],[1.,0.,0.],[2.,0.,0.]]
    rows = [dict(tick=0,tool_m=goals[0]),dict(tick=7,tool_m=[1.002,0.,0.])]
    sites = study.deadlines(rows,[0,7,16],goals)
    assert [s["passes"] for s in sites] == [True,False,None]
    assert sites[-1]["error_m"] is None


def test_frozen_feedforward_and_scored_waypoint_replays():
    archive = json.loads((study.budget.bc.ROOT/"embodiment-development-policy-loaded-replay-v1.json").read_text())
    parent = study.budget.load(*study.SOURCE)
    assert archive["deadline_ticks"] == [0,7,16,27]
    cases = archive["cases"]
    assert len(cases) == len({(c["design_sha256"],c["policy"]) for c in cases}) == 4
    for case in cases:
        p, = [r for r in parent["results"] if (r["design_sha256"],r["policy"])==(case["design_sha256"],case["policy"])]
        start = p["samples"][0]
        expected = np.array(start["unloaded_nm"])+archive["payload_kg"]*np.array(start["unit_nm_per_kg"])
        assert case["max_feedforward_check_nm"] < 1e-10
        assert [r["plant_hz"] for r in case["runs"]] == [200,400]
        for run in case["runs"]:
            assert run["rows"][0]["q_rad"] == start["q_rad"]
            np.testing.assert_allclose(run["rows"][0]["command"]["requested_nm"],expected,atol=1e-12,rtol=0)
            for s in run["deadlines"]:
                if s["error_m"] is not None:
                    e = math.dist(run["rows"][s["tick"]]["tool_m"],s["goal_m"])
                    assert s["error_m"] == e and s["passes"] == (e<=.001)
            assert run["task_passes"] == (run["completed"] and all(s["passes"] for s in run["deadlines"]))
            cmds = [r["command"] for r in run["rows"] if r["command"]]
            assert run["clipped_commands"] == sum(bool(c["clipped_joints"]) for c in cmds)
            assert all(max(map(abs,c["applied_nm"]))<=10 for c in cmds)
