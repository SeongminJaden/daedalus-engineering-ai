import numpy as np
import pytest

from projects.manipulator import embodiment_reverse_replay as pilot
from projects.manipulator.embodiment_reverse_path import reverse_waypoints


def test_ideal_reverse_path_scores_the_correct_direction():
    _,_,arm,forward = next(pilot.qualified_designs())
    reverse = dict(waypoints=reverse_waypoints(forward))
    knots = np.array([r["q_rad"] for r in reverse["waypoints"]])
    series = [(q,v) for i,j,q,v,_ in pilot.segment_samples(knots,np.linspace(0.,2.,len(knots)),8)
              if j<8 or i==len(knots)-2]
    series.extend([(knots[-1],np.zeros(6))]*96)
    trace = [dict(update=2*k-1,q_rad=q,qd_rad_s=v,plant_steps=2) for k,(q,v) in enumerate(series) if k]
    results = pilot.score(arm,reverse,dict(control_trace=trace))
    assert results["transfer"]["observation_count"]==97
    assert results["transfer"]["tracking_position_rms_m"] < 1e-12
    assert 1e-6 < results["transfer"]["total_position_rms_m"] < 1e-4
    assert results["transfer"]["at_2s"]["total"]["angle_rad"] < 1e-7
    assert results["criterion"]["first_confirmed_s"]==2.25
    assert results["at_4s"]["position_norm_m"] < 1e-12


@pytest.mark.parametrize("phase",[0.,.5])
def test_failed_reverse_replay_uses_reversed_commands_and_preserves_stop(monkeypatch,phase):
    role,_,_,forward = next(pilot.qualified_designs())
    def abort(arm,design,sub,limit,**kwargs):
        assert design["waypoints"][0]["q_rad"]==forward["waypoints"][-1]["q_rad"]
        assert design["waypoints"][-1]["q_rad"]==forward["waypoints"][0]["q_rad"]
        assert kwargs["actual_payload_kg"]==.55 and kwargs["terminal_hold_updates"]==192
        return dict(status="sampled_joint_travel_violation",elapsed_s=1/192,stop_joints=["j3"],
                    clip_steps=[1]*6,peak_requested_nm=[12.]*6,control_trace=[])
    monkeypatch.setattr(pilot,"replay",abort)
    result = pilot.case((role,phase))
    assert not result["passed_sampled_task"] and result["at_4s"] is None
    assert result["fit"]["status"]=="hold_not_reached"
    assert result["minimum_torque_margin_nm"]==-2. and result["stop_joints"]==["j3"]
