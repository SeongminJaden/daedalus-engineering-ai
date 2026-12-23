import json
import math
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_path_bending as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-path-bending-v1.json"


def test_regeneration_and_terminal_vectors():
    result = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(result,sort_keys=True,indent=2) + "\n").encode()
    old = study.walls.fixed.load(study.PARENT,study.SHA)
    for c,p in zip(result["cases"],old["cases"],strict=True):
        last = c["samples"][-1]
        assert last["time_s"] == p["deadline_s"] and last["side"] == "left"
        for key in ("q_rad","v_rad_s","a_rad_s2","applied_nm","estimated_tcp_m","rigid_tcp_m"):
            assert last[key] == p[key]
        assert math.dist(last["estimated_tcp_m"],p["goal_m"]) == p["estimated_goal_error_m"]


def test_full_clock_and_torque_switch_without_reset():
    for c in json.loads(ARCHIVE.read_bytes())["cases"]:
        rows = c["samples"]
        assert len(rows) == 41 and len(set(r["time_s"] for r in rows)) == 40
        enter,exit_ = [r for r in rows if r["time_s"] == .025]
        assert [enter["side"],exit_["side"]] == ["left","right"]
        assert enter["q_rad"] == exit_["q_rad"] and enter["v_rad_s"] == exit_["v_rad_s"]
        assert enter["applied_nm"] != exit_["applied_nm"]
        assert max(r["elbow_projection_error_nm"] for r in rows) < 1e-8
        for r in rows:
            assert math.dist(r["estimated_tcp_m"],r["reference_tcp_m"]) == r["estimated_path_error_m"]


def test_rejects_modified_endpoint_parent(monkeypatch):
    load = study.walls.fixed.load
    def bad(name,sha):
        data = load(name,sha)
        if name == study.PARENT:
            data["cases"][0]["estimated_tcp_m"][0] += 1e-9
        return data
    monkeypatch.setattr(study.walls.fixed,"load",bad)
    with pytest.raises(ValueError,match="Endpoint failed exact parity"):
        study.study()
