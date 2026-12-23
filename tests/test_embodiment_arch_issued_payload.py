import json
import math
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_arch_issued_payload as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-issued-payload-v1.json"


def test_byte_reproduction_without_policy_calls(monkeypatch):
    def reject(*args, **kwargs):
        raise AssertionError("Policy must not be called")
    monkeypatch.setattr(study.prior.lineage.support.clone, "infer", reject)
    assert ARCHIVE.read_bytes() == (json.dumps(study.study(), indent=2, allow_nan=False)+"\n").encode()


def test_unloaded_control_fixed_clocks_and_loaded_equilibrium():
    result = json.loads(ARCHIVE.read_bytes())
    parent = study.prior.lineage.support.grid.fixed.load(*study.SOURCE)
    counts = {"abstained":0, "evaluated":0}
    durations = {}
    for pair,old in zip(result["pairs"], parent["pairs"], strict=True):
        for r,control in zip(pair["rows"],old["rows"],strict=True):
            counts[r["gate"]] += 1
            if r["gate"] == "abstained":
                assert r["scenarios"] is None
                continue
            assert r["scenarios"][0]["execution"] == control["execution"]
            assert [s["payload_kg"] for s in r["scenarios"]] == [0., .125, .25]
            assert r["duration_s"] == durations.setdefault(r["target_sha256"],control["duration_s"])
            for s in r["scenarios"]:
                run = s["execution"]
                assert run["sites"][-1]["time_s"] == r["duration_s"]
                assert run["max_elbow_residual_nm"] < 1e-8
                assert run["structural_samples"] > 0
                assert run["peaks"]["peak_stress_pa"]["peak_stress_pa"] > 0
                if run["failure"] is None:
                    assert math.isclose(math.dist(run["terminal_tcp_m"],r["goal_m"]),run["sites"][-1]["error_m"],abs_tol=1e-12)
                for c in run["commands"]:
                    np.testing.assert_array_equal(np.clip(c["requested_nm"],-10.,10.),c["applied_nm"])
    assert counts == {"abstained":16, "evaluated":4}
