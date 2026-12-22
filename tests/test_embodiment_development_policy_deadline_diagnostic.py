import json
import numpy as np
from projects.manipulator import embodiment_development_policy_deadline_diagnostic as study


def test_signed_cancellation_and_censored_windows():
    rows=[dict(tick=0,tool_m=[.0009,0.,0.],reference_error_m=.0006,command=None)]
    trial=dict(rows=rows,deadlines=[dict(tick=0,goal_m=[0.,0.,0.],error_m=.0009,passes=True),
                                   dict(tick=1,goal_m=[0.,0.,0.],error_m=None,passes=None)])
    first,missing=study.diagnose(trial,[0,1],[[.0015,0.,0.],[0.,0.,0.]],[[0.,0.,0.]]*2)
    assert not first["exact_reference_passes"] and first["tracking"]["actual_passes"]
    np.testing.assert_allclose(first["tracking"]["tool_minus_reference_m"],[-.0006,0.,0.])
    assert missing["tracking"] is None
    assert [x["status"] for x in missing["observed_window"]] == ["observed","unobserved","outside_schedule"]


def test_archive_error_closure_and_early_windows():
    d=study.study()
    assert d == json.loads((study.replay.budget.bc.ROOT/"embodiment-development-policy-deadline-diagnostic-v1.json").read_text())
    runs=[r for c in d["cases"] for r in c["runs"]]
    assert len(runs)==8
    for run in runs:
        for s in run["sites"]:
            t=s["tracking"]
            np.testing.assert_allclose(np.add(s["reference_minus_goal_m"],t["tool_minus_reference_m"]),t["tool_minus_goal_m"],atol=1e-14)
            assert s["exact_reference_passes"]
            if s["site"] in (1,2):
                assert t["prior_clipped_commands"]==0
                assert [w["passes"] for w in s["observed_window"]] == [False]*3
