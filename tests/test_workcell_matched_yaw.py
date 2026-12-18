import json

import numpy as np
import pytest

from scripts.workcell_frame_yaw import ROOT, study


def test_matched_magnitude_and_reference():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True, match_commands=True)
    assert not result["matches_web_400"]
    for case in result["cases"]:
        assert np.linalg.norm(case["translation_um"]) == pytest.approx(case["command_limit_um"])
        assert case["maximum_command_shift_um"] == pytest.approx(case["command_limit_um"])
        assert result["reference_index"] not in case["yaw_only_clear"] + case["translation_only_clear"]


def test_export_sweeps_and_paired_counts():
    yaw = json.loads((ROOT/"workcell-matched-yaw-v1.json").read_bytes())
    global_bias = json.loads((ROOT/"workcell-global-bias-v1.json").read_bytes())
    for key in ("visual_sha256", "collision_sha256", "source_sha256", "diameter_mm"):
        assert yaw[key] == global_bias[key]
    assert yaw["translation_sweeps"] == global_bias["global_sweeps"]
    for i, case in enumerate(yaw["cases"]):
        sweep = yaw["translation_sweeps"][i//2]
        assert sweep["worst_clear"] <= case["translation_clear"] <= sweep["best_clear"]
        assert case["clear"]-case["translation_clear"] == len(case["yaw_only_clear"])-len(case["translation_only_clear"])
        assert not set(case["yaw_only_clear"]).intersection(case["translation_only_clear"])
        assert yaw["reference_index"] not in case["yaw_only_clear"] + case["translation_only_clear"]
    assert [(r["translation_clear"],r["clear"]) for r in yaw["cases"][-2:]] == [(6,25),(6,20)]
