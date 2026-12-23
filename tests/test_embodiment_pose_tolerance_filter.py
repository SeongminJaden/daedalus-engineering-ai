import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_pose_tolerance_filter as study


def test_reproduces_archive_and_preserves_missing_corners():
    result = study.screen(150000.0, 5e-7)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-pose-tolerance-filter-v1.json"
    assert path.read_bytes() == (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    cases = result["cases"]
    assert len(cases) == 6
    assert all(len(c["rows"]) == 9 for c in cases)
    assert sum(r["demands"] is not None for c in cases for r in c["rows"]) == 26
    for case in cases:
        known = [r for r in case["rows"] if r["demands"]]
        assert len(known) == (7 if case["nominal_wall_mm"] == 3.5 else 3)
        assert case["continuous_interval_status"] == case["three_gauge_status"]
        assert case["three_gauge_status"] == ("unassessed" if case["nominal_status"] == "passes_scenario" else "excluded")


def test_corner_can_exclude_nominal_pass_and_equality_is_inclusive():
    short = next(c for c in study.screen(147000, 5e-7)["cases"]
                 if c["change_m"] < 0 and c["nominal_wall_mm"] == 3.5)
    assert short["nominal_status"] == "passes_scenario"
    assert short["continuous_interval_status"] == "excluded"
    peak = short["worst_observed"]["peak_root_stress_pa"]
    assert (peak["wall_mm"], peak["payload_kg"]) == (3.4, 0.25)
    equal = study.screen(peak["demands"]["peak_root_stress_pa"], 5e-7)
    matched = next(c for c in equal["cases"] if c["design_sha256"] == short["design_sha256"])
    assert matched["three_gauge_status"] == "unassessed"
    assert matched["worst_observed"]["peak_root_stress_pa"]["checks"]["peak_root_stress_pa"]


def test_omitted_and_invalid_limits():
    assert all(c["three_gauge_status"] == "unassessed" for c in study.screen()["cases"])
    assert all(c["three_gauge_status"] == "excluded" for c in study.screen(0)["cases"])
    with pytest.raises(ValueError):
        study.screen(float("nan"))
