import pytest
from projects.manipulator import embodiment_sequential_policy_task as task


@pytest.mark.parametrize("first_status",["pass","fail","stopped","abstained"])
def test_achieved_observation_or_blocked_suffix(monkeypatch,first_status):
    arm=task.source.panel.prior.build_arm()
    seed=list(task.transfer.SEED)
    achieved=[x+.001 for x in seed]
    velocity=[.003]*6
    calls=[]
    starts=[]
    def gate(model,req,identity):
        calls.append(req)
        return dict(command_m=req["goal_xyz"] if first_status!="abstained" else None)
    def solver(arm,q,command,goal):
        return dict(q_rad=q,status="converged",within_limits=True)
    def leg(arm,q,v,end,goal):
        starts.append((q,v))
        return dict(completed=first_status!="stopped",trace=[dict(q_rad=achieved,qd_rad_s=velocity)])
    monkeypatch.setattr(task.source,"issue",gate)
    monkeypatch.setattr(task.source.panel.prior,"retarget",solver)
    monkeypatch.setattr(task,"leg",leg)
    monkeypatch.setattr(task.schedule.parent.beam,"evaluate",lambda *args:dict(status=first_status))
    report=task.route(arm,dict(support=[]),"example")
    if first_status=="pass":
        assert len(calls)==2 and starts==[(seed,[0.]*6),(achieved,velocity)]
        assert calls[1]["tool_xyz"]==task.forward_kinematics(arm,achieved).tool_position().tolist()
        assert report["task_pass"] is True
    else:
        assert len(calls)==1 and report["rows"][1]["request"] is None
        assert report["rows"][1]["status"]=="blocked_by_prior_waypoint" and not report["task_pass"]


def test_source_tamper(tmp_path):
    p=tmp_path/"wrong"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        task.study(p)


def test_servo_reads_carried_velocity_before_first_applied_command(monkeypatch):
    import numpy as np
    arm=task.source.panel.prior.build_arm()
    q=list(task.transfer.SEED)
    v=[.003,-.002,.001,.002,-.004,.001]
    expected=task.schedule.servo.requested_torque(arm,np.array(q),np.array(v),-12*np.array(v))
    def next_invalid(plant,current,velocity,torque,dt):
        np.testing.assert_allclose(velocity,v)
        np.testing.assert_allclose(torque,np.clip(expected,-4,4))
        return np.full(6,100.),velocity
    monkeypatch.setattr(task.schedule.servo,"midpoint_step",next_invalid)
    r=task.leg(arm,q,v,q,task.GOALS[0])
    assert not r["completed"] and r["stop"]["substep"]==1 and r["goal_pass"] is None


def test_two_leg_plant_handoff_with_oracle_fixture(monkeypatch):
    """Exercise real dynamics with a test-only command oracle, outside the policy result."""
    import numpy as np
    arm=task.source.panel.prior._changed_forearm_length(task.source.panel.prior.build_arm(),-.02)
    seed=np.array(task.transfer.SEED)
    goals=[]
    for angle in (.001,.002):
        q=seed.copy()
        q[0]+=angle
        goals.append(tuple(task.forward_kinematics(arm,q).tool_position().tolist()))
    monkeypatch.setattr(task,"GOALS",tuple(goals))
    monkeypatch.setattr(task.source,"issue",lambda model,request,identity:dict(command_m=request["goal_xyz"]))
    result=task.route(arm,dict(support=[]),"test_oracle")
    first,second=result["rows"]
    assert result["task_pass"] and first["status"]==second["status"]=="pass"
    end=first["run"]["trace"][-1]
    assert second["start_q_rad"]==end["q_rad"] and second["start_qd_rad_s"]==end["qd_rad_s"]
    assert np.linalg.norm(end["qd_rad_s"])>0
    assert second["request"]["tool_xyz"]==task.forward_kinematics(arm,end["q_rad"]).tool_position().tolist()
