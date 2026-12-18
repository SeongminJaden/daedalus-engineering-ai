import json
import math

import pytest

from projects.manipulator.embodiment_forward import ROOT
from projects.manipulator.embodiment_shared import study


def test_shared_target_path_errors_and_interval_clipping():
    report=study()
    archive=json.loads((ROOT/"embodiment-shared-v1.json").read_bytes())
    assert len({tuple(r["ik_q_rad"]) for r in report["cases"]})==2
    for case,saved in zip(report["cases"],archive["cases"],strict=True):
        trace=case["hold"]["path"]
        errors=[math.dist(r["tool_position_m"],report["target_base_m"]) for r in trace]
        assert case["initial_error_m"]<report["ik_tolerance_m"]
        assert max(errors)==pytest.approx(case["peak_sampled_error_m"],abs=1e-10)
        assert saved["rms_sampled_error_m"]==pytest.approx(case["rms_sampled_error_m"],abs=1e-10)
        assert [sum(r["clipped_in_previous_step"][i] for r in trace) for i in range(6)]==case["hold"]["saturated_steps_by_joint"]
        if case["hold"]["output_limits_nm"][1]==2.:
            assert case["peak_sampled_tool_speed_m_s"]>1
        else:
            assert case["peak_sampled_tool_speed_m_s"]==0
