import json
import math
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_arch_issued_action_feedback as experiment

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-issued-action-feedback-v1.json"


def test_regeneration_without_inference(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("Replaying an archived action should never query a policy")
    monkeypatch.setattr(experiment.lineage.support.clone, "infer", unexpected)
    assert ARCHIVE.read_bytes() == (json.dumps(experiment.study(),indent=2,allow_nan=False)+"\n").encode()


def test_shared_timing_goal_and_structural_controls():
    data = json.loads(ARCHIVE.read_text())
    rows = [r for p in data["pairs"] for r in p["rows"]]
    issued = [r for r in rows if r["gate"] == "evaluated"]
    assert len(rows) == 20 and len(issued) == 4
    assert all(r["execution"] is None and r["trial"] is None for r in rows if r["gate"] == "abstained")
    for r in issued:
        pair = [c for c in issued if r["target_sha256"] == c["target_sha256"]]
        assert len(pair) == 2
        assert r["duration_s"] == 2*max(c["retiming"]["minimum_common_segment_s"] for c in pair)
        run = r["execution"]
        assert run["failure"] is None and run["clipped_commands"] == 0
        assert math.isclose(math.dist(run["terminal_tcp_m"],r["goal_m"]),run["sites"][-1]["error_m"], rel_tol=0, abs_tol=1e-12)
        assert math.dist(run["terminal_tcp_m"],r["command_target_m"]) == run["command_error_m"]
        assert run["sites"][-1]["passes"] and run["max_elbow_residual_nm"] < 1e-8
        assert run["peaks"]["peak_stress_pa"]["peak_stress_pa"] > 0 and run["peaks"]["tip_displacement_m"]["tip_displacement_m"] > 0
        for c in run["commands"]:
            np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-10,10))
