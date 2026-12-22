import json
import math
import pytest
from projects.manipulator import embodiment_development_policy_cadence as study


def test_clock_and_missing_deadlines():
    with pytest.raises(ValueError,match="multiple"):
        study.replay.run(None,[],[],[],400,control_hz=39)
    goal=[.4,.2,0.]
    baseline=dict(deadlines=[dict(tick=7,error_m=.002,goal_m=goal,passes=False)],
                  rows=[dict(tick=7,reference_error_m=.0019)])
    changed=dict(deadlines=[dict(tick=14,error_m=None,goal_m=goal,passes=None)],rows=[])
    pair,=study.compare(baseline,changed)
    assert pair["time_s"]==.35 and pair["goal_error_change_m"] is None and pair["changed_pass"] is None
    changed["deadlines"][0]["tick"]=7
    with pytest.raises(ValueError,match="times"):
        study.compare(baseline,changed)


def test_four_new_replays_pair_at_physical_deadlines():
    data=json.loads((study.replay.budget.bc.ROOT/"embodiment-development-policy-cadence-v1.json").read_text())
    base=study.replay.budget.load(*study.diagnostic.SOURCE)
    assert data["plant_hz"]==400 and (data["baseline_control_hz"],data["changed_control_hz"])==(20,40)
    assert len({(c["policy"],c["design_sha256"]) for c in data["cases"]})==4
    for c in data["cases"]:
        original,=[e for e in base["cases"] if (e["policy"],e["design_sha256"])==(c["policy"],c["design_sha256"])]
        before,=[r for r in original["runs"] if r["plant_hz"]==400]
        after=c["changed_run"]
        assert c["baseline_run_sha256"]==study.replay.budget.bc._digest(before)
        assert c["knots_sha256"]==original["knots_sha256"]
        assert after["rows"][0]==before["rows"][0]
        assert [s["tick"] for s in after["deadlines"]]==[0,14,32,54]
        assert [p["time_s"] for p in c["deadline_comparison"]]==[0,.35,.8,1.35]
        assert study.compare(before,after)==c["deadline_comparison"]
        for s in after["deadlines"]:
            if s["error_m"] is not None:
                error=math.dist(after["rows"][s["tick"]]["tool_m"],s["goal_m"])
                assert error==s["error_m"] and s["passes"]==(error<=.001)
