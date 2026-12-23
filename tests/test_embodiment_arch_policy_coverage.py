import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_policy_coverage as study


def test_exact_archive_and_denominators():
    result = study.study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-policy-coverage-v1.json"
    assert path.read_bytes() == (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
    assert len(result["cases"]) == 18 and result["task"]["split"] == "held_out"
    for c in result["cases"]:
        assert (c["issued"], c["abstained"], c["observed_passes"]) == (2, 7, 2)
        assert (c["issued_pass_fraction"], c["end_to_end_pass_fraction"]) == (1, 2/9)
        assert c["negative_control"]["gate"] == "abstained"
        assert all(t["terminal_error_m"] is None for t in c["targets"] if t["gate"] == "abstained")


def test_interactions_from_individual_errors():
    result = study.study()
    for contrast in result["payload_250g_minus_0g_interactions"]:
        def err(change, mass):
            c, = [c for c in result["cases"] if (c["forearm_change_m"], c["wall_mm"], c["payload_kg"])
                  == (change, contrast["wall_mm"], mass)]
            return next(t for t in c["targets"] if t["target_sha256"] == contrast["target_sha256"])["terminal_error_m"]
        assert contrast["change_in_nominal_minus_short_error_m"] == pytest.approx(
            (err(0,.25)-err(0,0))-(err(-.02,.25)-err(-.02,0)), abs=1e-16)


def test_abstention_cannot_be_executed(monkeypatch):
    load = study.source.fixed.load
    def bad(*args):
        parent = load(*args)
        parent["pairs"][0]["rows"][0]["response_sha256"] = "unexpected"
        return parent
    monkeypatch.setattr(study.source.fixed, "load", bad)
    with pytest.raises(ValueError, match="Abstention"):
        study.study()
