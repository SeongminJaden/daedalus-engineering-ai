import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_short_length_calibration as study


def setup():
    source=study.lengths.source.panel.prior
    nominal=source._changed_forearm_length(source.build_arm(),-.02)
    return nominal,[0.,-.5,1.,0.,-.5,0.],[0.,-.48,.97,0.,-.5,0.],[.499,.152,.001]


def test_controller_and_plant_binding(monkeypatch):
    control,seed,end,goal=setup()
    plant=study.lengths.candidate(control,.0005)
    commands,steps=[],[]
    def requested(model,q,v,desired):
        assert model is control
        commands.append(desired)
        return np.full(6,5.)
    def step(model,q,v,tau,dt):
        assert model is plant and dt==1/256
        np.testing.assert_array_equal(tau,np.full(6,4.))
        steps.append(dt)
        return q,v
    monkeypatch.setattr(study.schedule.servo,"requested_torque",requested)
    monkeypatch.setattr(study.schedule.servo,"midpoint_step",step)
    run=study.replay(plant,control,seed,end,goal)
    assert len(steps)==160 and len(commands)==20 and run["clipped_commands"]==20
    assert run["terminal_task_error_m"]==pytest.approx(np.linalg.norm(forward_kinematics(plant,seed).tool_position()-goal))


def test_identical_geometry_matches_archived_algorithm(monkeypatch):
    arm,seed,end,goal=setup()
    monkeypatch.setattr(study.schedule.servo,"requested_torque",lambda arm,q,v,a:a)
    monkeypatch.setattr(study.schedule.servo,"midpoint_step",lambda arm,q,v,tau,dt:(q+v*dt,v+tau*dt))
    matched=study.schedule.replay(arm,seed,end,goal,20)
    test=study.replay(arm,arm,seed,end,goal)
    for a,b in zip(matched["trace"],test["trace"],strict=True):
        assert all(a[k]==b[k] for k in b)
    assert test["terminal_task_error_m"]==matched["terminal_task_error_m"]


def test_tampered_source_refused(tmp_path):
    p=tmp_path/"invalid"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        study.study(p,p)
