import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_calibration_leg as m


@pytest.mark.parametrize("mode",["matched","stale"])
def test_frozen_leg_and_actual_settling(mode):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibration-leg-v1.json").read_text())
    m.fb.bc.verify(d)
    pair=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    assert pair["ranked_pairs"][0]["ticks"]==[0,60]
    assert pair["ranked_pairs"][0]["stop_cost"]["segment_ticks"][0]==d["leg_ticks"]==82
    assert d["target_q_rad"]==pair["poses"]["60"]["q_rad"]
    src=m.fb.dynamics.load(m.previous.thin.SOURCE,pair["source_sha256"])
    plant=m.access.geometry(m.access.loaded.model.source.matched.inputs()[-2],src["sections"])
    case=d["cases"][mode]
    assert case["controller_sha256"]==src["sections"]["3" if mode=="stale" else "2"]["arm_sha256"]
    assert len(case["leg"]["trace"])==83 and case["leg"]["termination"]=="complete"
    for name,phase in (("arrival","leg"),("final","hold")):
        obs=case[name]
        state=tuple(np.array(obs[k]) for k in ("q_rad","v_rad_s"))
        assert m.observe(plant,state,d["target_q_rad"])==obs
        assert obs["position_error_m"]==pytest.approx(case[phase]["trace"][-1]["position_norm_m"])
        assert obs["tcp_speed_m_s"]==pytest.approx(case[phase]["trace"][-1]["speed_m_s"])
        assert case[phase]["clipped_updates"]==0 and case[phase]["clearance"]["observed_sampled_pass"]
    assert case["verification"]["eligible"]==(mode=="matched")
    assert case["hold"]["trace"][0]["speed_m_s"]==case["arrival"]["tcp_speed_m_s"]
