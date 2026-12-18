import json

import pytest

from projects.manipulator.embodiment_forward import ROOT,frozen_arms,hold


def test_onset_and_uncapped_controls():
    archive = json.loads((ROOT/"embodiment-saturation-v1.json").read_bytes())
    assert len(archive["cases"])==18
    for role,_,arm in frozen_arms():
        for elbow in (10.,20.):
            result = hold(arm,[10.,2.,elbow,10.,10.,10.],.005,20,.5,(.04,.02,0.),trace_joint=2)
            row = next(r for r in archive["cases"] if r["role"]==role and r["dt_s"]==.005 and r["output_limits_nm"][2]==elbow)
            assert row["final_tool_drift_m"]==pytest.approx(result["final_tool_position_error_m"],abs=1e-10)
            events = [r for r in result["joint_trace"] if abs(r["requested_nm"])>elbow]
            assert row["saturated_steps_by_joint"][2]==len(events)
            if elbow==10.:
                assert events[0]["step"]==row["elbow_first_saturated"]["step"]
                assert abs(row["elbow_preceding_sample"]["requested_nm"])<=elbow
            else:
                assert not events and row["elbow_first_saturated"] is None
