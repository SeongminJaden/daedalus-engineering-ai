import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_composite_hold as model


def test_exact_arrivals_and_independent_window_scoring():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-composite-hold-v1.json"
    data=json.loads(path.read_text())
    read=model.outbound.plant.prior.fb.dynamics.load
    parent=read(*model.SOURCE)
    assert data["cases"]["original"]==read(*model.outbound.CONTROL)["cases"]["2mm"]["275"]["hold"]
    for key,case in data["cases"].items():
        a=parent["cases"][key]["actual_final"]
        assert case["initial_state"]=={k:a[k] for k in ("q_rad","v_rad_s")}
        assert case["carried_integral_rad_s2"]==parent["frozen_integral_rad_s2"]
        assert np.linalg.norm(case["initial_state"]["v_rad_s"])>0
        poses,commands=case["poses"],case["commands"]
        for label in ("kinematic","command","combined"):
            first=None
            for end in range(12,len(poses)):
                motion=all(p["position_error_m"]<=.0005 and p["tcp_speed_m_s"]<=.001 for p in poses[end-12:end+1])
                residual=all(max(map(abs,c["channel_residual_nm"]))<=data["command_residual_limit_nm"] for c in commands[end-12:end])
                if (motion if label=="kinematic" else residual if label=="command" else motion and residual):
                    first=end
                    break
            assert case["first_end_ticks"][label]==first
        assert case["torque_headroom_nm"]==pytest.approx(10.-np.max(np.abs([c["requested_nm"] for c in commands])))
        assert len(commands)<=72 and (case["release_state"] is not None)==case["release_eligible"]
