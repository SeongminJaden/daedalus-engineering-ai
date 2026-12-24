from copy import deepcopy
import pytest

from projects.manipulator import embodiment_joint_demo_duration_decision as model


def sample_run():
    deadlines = []
    for i, error in enumerate([0., .001, .002, .0008, None]):
        deadlines.append(dict(time_s=.05*i, status="source_rejected" if i==4 else "assessed",
                              achieved=None if error is None else {"goal_error_m":error}))
    return dict(deadlines=deadlines, issued_commands=3, clipped_commands=0, termination=None,
                peak_applied_nm=4., peak_root_stress_pa=100000., peak_tip_displacement_m=.5e-6)


def test_thresholds_are_inclusive_and_initial_is_separate():
    r = sample_run()
    args = (.001, 2, (4.,100000.,.5e-6))
    result = model.assess(r,*args)
    assert result["status"]=="pass"
    assert result["timed_assessed"]==3 and result["timed_passes"]==2
    assert result["initial"]["within_tracking_limit"]
    assert result["rejected_control"]["within_tracking_limit"] is None
    assert model.assess(r,.001,3,args[2])["status"]=="fail"
    for axis in range(3):
        limits = list(args[2])
        limits[axis] *= .99999
        assert model.assess(r,.001,2,limits)["checks"][model.DEMAND[axis]] is False


def test_blocked_or_incomplete_never_enters_frontier():
    r = sample_run()
    for row in r["deadlines"][1:4]:
        row.update(achieved=None,status="blocked_suffix")
    r.update(issued_commands=0,**dict.fromkeys(model.DEMAND))
    result = model.assess(r,1.,0,(4.,100000.,.5e-6))
    assert result["status"]=="unassessed" and result["timed_assessed"]==0
    assert result["initial"]["within_tracking_limit"] and result["checks"]["timed_pass_count"] is None
    assert result["terminal_error_m"] is None and model.frontier([result])==[]


def test_frontier_ties_tradeoff_and_dominated_options():
    a = model.assess(sample_run(),.001,1,(4.,100000.,.5e-6))
    options = [dict(deepcopy(a),option_id=s) for s in ["fast","slow","worse","fast-tie","failed"]]
    options[1].update(scheduled_duration_s=.3,terminal_error_m=.0003)
    options[2].update(peak_applied_nm=4.1)
    options[4].update(status="fail",terminal_error_m=0.)
    assert model.frontier(options)==["fast","slow","fast-tie"]


def test_tampered_source_or_invalid_limits_fail(tmp_path):
    p=tmp_path/"changed.json"
    p.write_text("{}")
    kwargs=dict(max_goal_error_m=.001,min_timed_passes=1,max_torque_nm=4.,max_stress_pa=100000.,max_deflection_m=.5e-6)
    with pytest.raises(ValueError,match="hash mismatch"):
        model.screen(p,**kwargs)
    with pytest.raises(ValueError,match="nonnegative"):
        model.screen(p,**(kwargs|{"max_stress_pa":float("nan")}))
