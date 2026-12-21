import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_access_matched as m


def test_speed_at_entry_and_cycle_aggregation():
    _,_,pair,goal,_,arm,_=m.model.source.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    v=np.arange(6)*.01
    item=m.entry(arm,(q,v),goal)
    step=1e-6
    xyz=lambda angle:m.forward_kinematics(arm,angle).tool_position()
    speed=np.linalg.norm((xyz(q+step*v)-xyz(q-step*v))/(2*step))
    assert item["tcp_speed_m_s"]==pytest.approx(speed,abs=1e-9)
    def phase(torque,clip,gaps):
        return dict(requested_headroom_nm=torque,clipped_updates=clip,clearance={"minima":{"observed":{
            k:{"margin_m":v} for k,v in zip(("ground","stand","nonadjacent"),gaps)}}})
    result=m.envelope([phase(7.,1,(.2,.01,.03)),phase(6.,2,(.1,.15,.02))])
    assert result==dict(torque_headroom_nm=6.,clips=3,minimum_observed_m=dict(ground=.1,stand=.01,nonadjacent=.02))


def test_archive_clock_state_and_baseline():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-access-matched-v1.json").read_text())
    m.fb.bc.verify(doc)
    src=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    assert doc["pre_task_ticks"]==136 and doc["controller_hz"]==48
    for hz,r in doc["rates_hz"].items():
        old=src["rates_hz"][hz]
        assert 96+old["hold"]["confirmed_dwell_s"]*48==136
        assert r["approach"]["sample_count"]==137
        assert r["settled_entry"]["q_rad"]==old["selected_state"]["q_rad"]
        assert r["task"]["knot_checks"]==m.settled.knot_checks(r["task"]["knot_errors"])
        assert r["task"]["minus_settled"]==m.replay.prior.difference(r["task"],old["settled_task"])
        assert r["entry"]["task_position_error_m"]==pytest.approx(r["task"]["knot_errors"][0]["task_error_m"])
        assert r["task"]["sample_count"]==73
