import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_arch_fallback_wall_feedback as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-wall-feedback-v1.json"


def test_byte_replay_and_paired_commands():
    archive = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(archive, indent=2, allow_nan=False) + "\n").encode()
    assert archive["policy_command"] is None
    assert [c["wall_mm"] for c in archive["cases"]] == [2, 4]
    assert len({c["design_sha256"] for c in archive["cases"]}) == 2
    for c in archive["cases"]:
        run = c["feedback"]
        assert run["failure"] is None and run["clipped_commands"] == 0
        assert [cmd["time_s"] for cmd in run["commands"]] == [0., .025]
        for cmd in run["commands"]:
            np.testing.assert_array_equal(cmd["applied_nm"],np.clip(cmd["requested_nm"],-10.,10.))
        assert [s["time_s"] for s in run["sites"]] == [0., archive["duration_s"]]
        assert run["sites"][0]["error_m"] == 0
        assert 0 < run["sites"][1]["error_m"] < .001


def test_incompatible_duration_remains_unassessed():
    bounded = dict(status="bounded", minimum_common_segment_s=.02, maximum_common_segment_s=None)
    assert study.common_duration([bounded, dict(bounded,minimum_common_segment_s=.03)]) == .06
    assert study.common_duration([dict(bounded,maximum_common_segment_s=.039),bounded]) is None
    assert study.common_duration([bounded, dict(status="missing_waypoint")]) is None
