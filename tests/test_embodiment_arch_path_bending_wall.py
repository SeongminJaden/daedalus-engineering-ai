import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_path_bending_wall as study


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-path-bending-wall-v1.json"


def test_exact_regeneration_with_four_replays(monkeypatch):
    original = study.load.replay
    runs = []
    def counted(arm,*args):
        runs.append(arm.link("forearm").genome.section.wall_thickness_m)
        return original(arm,*args)
    monkeypatch.setattr(study.load,"replay",counted)
    result = study.study()
    assert runs == [.003,.0035,.003,.0035]
    assert ARCHIVE.read_bytes() == (json.dumps(result,sort_keys=True,indent=2)+"\n").encode()


def test_controls_roster_and_clock():
    parent = study.load.walls.fixed.load(study.PARENT,study.SHA)
    result = json.loads(ARCHIVE.read_bytes())
    for arm in parent["cases"]:
        group = [c for c in result["cases"] if c["forearm_change_m"] == arm["forearm_change_m"]]
        assert [c["wall_mm"] for c in group] == [3,3.5,4]
        original, = [r for r in arm["runs"] if r["payload_kg"] == .25]
        assert group[-1]["run"] == original
        for c in group:
            assert c["estimated_goal_pass"] and c["rigid_goal_pass"]
            assert c["run"]["rigid_fk_parity_m"] <= 1e-12
            assert [(r["time_s"],r["side"],r["reference_tcp_m"]) for r in c["run"]["samples"]] == [
                (r["time_s"],r["side"],r["reference_tcp_m"]) for r in original["samples"]]


def test_wrong_traced_action_rejected(monkeypatch):
    loader = study.load.walls.fixed.load
    def bad(name,sha):
        d = loader(name,sha)
        if name == study.PARENT:
            d["cases"][0]["trial_sha256"] = "changed"
        return d
    monkeypatch.setattr(study.load.walls.fixed,"load",bad)
    with pytest.raises(ValueError,match="reference differs"):
        study.study()
