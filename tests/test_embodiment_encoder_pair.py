import pytest

from projects.manipulator import embodiment_encoder_pair as pair


def fake_run(design, count):
    q = design["waypoints"][-1]["q_rad"]
    trace = [dict(update=i,start_s=i/96,end_s=(i+1)/96,plant_steps=2,q_rad=q,
                  qd_rad_s=[0.]*6,clipped=[i==2,i==193,False,False,False,False]) for i in range(count)]
    return dict(status="completed" if count==288 else "sampled_joint_travel_violation",
                elapsed_s=count/96,control_trace=trace)


def test_transfer_hold_boundary_and_per_phase_clips():
    _,_,arm,design = next(pair.qualified_designs())
    path,hold = pair.phases(arm,design,fake_run(design,288))
    assert len(path["matched_ticks"])==97 and hold["samples"]==49
    assert path["clip_counts"]==[1,0,0,0,0,0]
    assert hold["clip_counts"]==[0,1,0,0,0,0]
    assert path["terminal"]["position_norm_m"] < 1e-14
    assert hold["at_3s"]["time_s"]==3.
    assert hold["at_3s"]["angle_rad"]==pytest.approx(0.)


@pytest.mark.parametrize("count,transfer_reached,hold_samples",[(55,False,0),(196,True,3)])
def test_travel_failure_retains_achieved_portion(count,transfer_reached,hold_samples):
    _,_,arm,design = next(pair.qualified_designs())
    path,hold = pair.phases(arm,design,fake_run(design,count))
    assert (path["terminal"] is not None)==transfer_reached
    assert (path["status"]=="completed")==transfer_reached
    assert hold["samples"]==hold_samples
    assert hold["at_3s"] is None
