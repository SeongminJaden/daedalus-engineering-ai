import json
import math
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_arch_terminal_bending as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-terminal-bending-v1.json"


def test_exact_regeneration_and_rigid_parity():
    report = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    assert [c["forearm_change_m"] for c in report["cases"]] == [-.02, 0.]
    for c in report["cases"]:
        assert c["rigid_parity_error_m"] == 0 and c["elbow_projection_error_nm"] < 1e-12
        assert c["side"] == "left" and c["held_command_start_s"] < c["deadline_s"]
        assert math.dist(c["goal_m"], c["estimated_tcp_m"]) == c["estimated_goal_error_m"]
        assert 1e-6 < c["error_change_m"] < 1.4e-6 and c["estimated_goal_pass"]


def test_rotated_frame_small_angle_lever_and_zero():
    rotation = np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
    lever = np.array([.12,0.,0.])
    shifted, turned = study.tcp_terms(rotation,lever,np.array([0.,0.,.001]),np.array([0.,.0002,0.]))
    np.testing.assert_allclose(shifted,[-.0002,0.,0.])
    np.testing.assert_allclose(turned,[0.,.00012,0.])
    np.testing.assert_array_equal(study.tcp_terms(rotation,lever,np.zeros(3),np.zeros(3)),np.zeros((2,3)))


def test_source_tcp_mismatch_stops_before_beam(monkeypatch):
    load = study.walls.fixed.load
    def corrupted(name, sha):
        src = load(name, sha)
        if name == study.coverage.SOURCE:
            row = next(r for r in src["pairs"][0]["rows"] if r["name"] == study.NAME)
            scenario = next(s for s in row["walls"]["4"]["scenarios"] if s["payload_kg"] == .125)
            scenario["execution"]["terminal_tcp_m"][1] += 1e-9
        return src
    monkeypatch.setattr(study.walls.fixed, "load", corrupted)
    with pytest.raises(ValueError, match="Rigid terminal FK"):
        study.study()
