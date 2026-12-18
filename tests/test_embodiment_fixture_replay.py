from copy import deepcopy

import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_replay as pilot


def test_independent_hold_endpoint_and_inclusive_deadline():
    arm,task,design = pilot.inputs("candidate")
    q = design["waypoints"][-1]["q_rad"]
    trace = [dict(update=tick*2-1,q_rad=q,qd_rad_s=[0.]*6,plant_steps=2) for tick in range(96,193)]
    passing = pilot.score(arm,task,design,dict(control_trace=trace))
    assert passing["criterion"]["first_confirmed_s"] == 2.25
    assert passing["at_4s"]["position_norm_m"] < 1e-7
    displaced = deepcopy(task)
    displaced["finish"]["position_m"][1] += .001
    changed = pilot.score(arm,displaced,design,dict(control_trace=trace))
    assert not changed["criterion"]["ever_qualified"]
    np.testing.assert_allclose(np.subtract(changed["at_4s"]["position_base_m"],passing["at_4s"]["position_base_m"]),
                               [0.,-.001,0.],atol=1e-12)


def test_incomplete_feedback_retained(monkeypatch):
    monkeypatch.setattr(pilot,"replay",lambda *args,**kwargs:dict(status="sampled_joint_travel_violation",
        elapsed_s=.005,stop_joints=["j2_shoulder"],clip_steps=[0,1,0,0,0,0],peak_requested_nm=[0.,11.,0.,0.,0.,0.],
        control_trace=[]))
    row = pilot.case("baseline")
    assert row["at_2s"] is None and row["at_4s"] is None
    assert row["fit"]["status"] == "hold_not_reached"
    assert row["transfer_samples"] == 1 and not row["passed_sampled_task"]


def test_frozen_load_hash_required(monkeypatch):
    monkeypatch.setattr(pilot,"LOAD_SHA256","invalid")
    with pytest.raises(ValueError,match="digest"):
        pilot.inputs("candidate")
