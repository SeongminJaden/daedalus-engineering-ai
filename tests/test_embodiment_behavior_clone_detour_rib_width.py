import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_rib_width as model


def test_preserves_baseline_and_adjacent_tested_width_failure():
    result = model.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-rib-width-v1.json"
    assert result == json.loads(path.read_text())
    assessed = [r for r in result["rows"] if r["options"]]
    assert len(assessed) == 3 and len(result["rows"]) == 9
    for row in assessed:
        by_width = {r["width_mm"]:r for r in row["options"]}
        assert row["first_passing_tested_width_mm"] == 12.5
        for width in (12,12.25):
            assert "normal_pa" in by_width[width]["cases"]["thick"]["failed"]
        assert by_width[12.5]["passes"]
        assert "hub_half_width_mm" in by_width[22]["cases"]["thin"]["failed"]
        assert "channel_inner_half_width_mm" in by_width[54]["cases"]["thin"]["failed"]
        for case in row["sampled_wrist_replay"].values():
            assert case["outer"]["counts"] == {"separated":711}
            assert case["outer"]["minimum"]["margin_m"] == pytest.approx(.0025)
            assert case["connector"]["counts"] == {"envelope_overlap":711}
