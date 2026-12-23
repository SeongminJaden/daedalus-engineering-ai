import json
import math
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_path_bending_payload as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-path-bending-payload-v1.json"


def test_reproduce_and_terminal_parity():
    result = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    assert [c["forearm_change_m"] for c in result["cases"]] == [-.02,0.]
    for c in result["cases"]:
        assert [r["payload_kg"] for r in c["runs"]] == [0.,.25]
        for r in c["runs"]:
            assert r["rigid_fk_parity_m"] <= 1e-12
            assert r["estimated_goal_error_m"] == math.dist(r["samples"][-1]["estimated_tcp_m"],c["goal_m"])


def test_sample_pairing_and_left_right_commands():
    result = json.loads(ARCHIVE.read_bytes())
    for c in result["cases"]:
        a,b = c["runs"]
        assert a["commands_sha256"] != b["commands_sha256"]
        assert len(a["samples"]) == len(b["samples"]) == len(c["delta_250g_minus_0g"]) == 41
        for lo,hi,delta in zip(a["samples"],b["samples"],c["delta_250g_minus_0g"],strict=True):
            assert (lo["time_s"],lo["side"],lo["reference_tcp_m"]) == (hi["time_s"],hi["side"],hi["reference_tcp_m"])
            assert delta["estimated_path_error_m"] == hi["estimated_path_error_m"]-lo["estimated_path_error_m"]
        for r in (a,b):
            left,right = [s for s in r["samples"] if s["time_s"] == .025]
            assert left["q_rad"] == right["q_rad"] and left["applied_nm"] != right["applied_nm"]
            assert max(s["elbow_projection_error_nm"] for s in r["samples"]) < 1e-8


def test_refuse_changed_response_identity(monkeypatch):
    load = study.walls.fixed.load
    def bad(name,sha):
        d = load(name,sha)
        if name == study.PARENT:
            d["cases"][0]["response_sha256"] = "changed"
        return d
    monkeypatch.setattr(study.walls.fixed,"load",bad)
    with pytest.raises(ValueError,match="Unmatched"):
        study.study()
