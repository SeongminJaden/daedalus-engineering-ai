import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_behavior_clone_detour_adapter_pair as model


def test_reproduction_failures_and_mass_closure():
    file = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-adapter-pair-v1.json"
    result = model.study()
    assert result == json.loads(file.read_text())
    by_section = {tuple(row["dimensions_mm"]): row["profiles"] for row in result["candidates"]}
    assert sum(profile["passes_all"] for rows in by_section.values() for profile in rows) == 4
    for key, rows in by_section.items():
        assert rows[0]["passes_all"]
        assert rows[1]["passes_all"] == (key == (70, 100, 1.4))
        assert "mass_g" in rows[2]["cases"]["thick"]["failed"]
        for row in rows:
            assert row["elbow_wrist_lengths_mm"] == pytest.approx([50.2, 12.1])
            w, h, t = row["channel_width_height_wall_mm"]
            area = w * h - (w - 2*t) * (h - t)
            assert row["combined_added_mass_g"] == pytest.approx(area * 62.3 * .0027 + 12.)
            case = row["cases"]["thick"]
            assert case["margins"]["mass_g"] == pytest.approx(200. - case["assembled_mass_g"])
    assert "side_clearance_mm" in by_section[(60, 100, 1.6)][1]["cases"]["thick"]["failed"]
