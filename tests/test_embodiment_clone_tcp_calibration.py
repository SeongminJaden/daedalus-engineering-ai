import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_clone_tcp_calibration as m


def test_reproduction_and_paired_geometry():
    report=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-clone-tcp-calibration-v1.json"
    assert report==json.loads(path.read_text())
    assert len(report["pairs"])==4
    for pair in report["pairs"]:
        stale,corrected=pair["cases"]
        assert stale["steps"][0]["increment"]["q_before_rad"]==corrected["steps"][0]["increment"]["q_before_rad"]
        for a,b in zip(stale["steps"],corrected["steps"],strict=True):
            assert a["request"]["goal_xyz"]==b["request"]["goal_xyz"]
            assert a["observation_error_m"]==pytest.approx(.020)
            assert b["observation_error_m"]==0


def test_zero_extension_recovers_reference_task_errors():
    src=m.prior.load(*m.SOURCE)
    bc=m.prior.clone.bc
    for pair in src["pairs"]:
        base=bc._changed_forearm_length(bc.build_arm(),pair["forearm_change_m"])
        rows=m.rollout(base,base,pair,src)
        assert all(r["actual_goal_error_m"]==old["goal_error_m"] for r,old in zip(rows,pair["steps"],strict=True))
        for a,b in zip(rows,rows[1:]):
            np.testing.assert_array_equal(a["achieved_m"],b["actual_before_m"])
