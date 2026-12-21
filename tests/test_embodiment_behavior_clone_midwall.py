import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_midwall as m


@pytest.mark.parametrize("wall",[2,3])
def test_fixed_controller_observed_posture_and_gate(wall):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-midwall-v1.json").read_text())
    m.fb.bc.verify(d)
    case=d["cases"][f"{wall}mm"]
    original=m.access.loaded.model.source.matched.inputs()[-2]
    def arm(w):
        return m.access.tare.beam.section_arm(original,(50,70,w))
    assert case["controller_sha256"]==m.fb.bc._digest(arm(2.5).model_dump(mode="json"))
    assert case["plant_sha256"]==m.fb.bc._digest(arm(wall).model_dump(mode="json"))
    assert case["commanded_base_tool_transform"]==d["cases"]["2mm"]["commanded_base_tool_transform"]
    final=case["final"]
    assert m.leg.observe(arm(wall),tuple(np.array(final[k]) for k in ("q_rad","v_rad_s")),d["target_q_rad"])==final
    assert final["position_error_m"]==pytest.approx(case["verification"]["terminal_position_error_m"])
    assert final["position_error_m"]>.0005 and not case["verification"]["eligible"]
    assert case["hold"]["termination"]=="budget_exhausted" and len(case["hold"]["trace"])==73
    for phase in ("motion","hold"):
        assert case[phase]["clipped_updates"]==0 and case[phase]["clearance"]["observed_sampled_pass"]
