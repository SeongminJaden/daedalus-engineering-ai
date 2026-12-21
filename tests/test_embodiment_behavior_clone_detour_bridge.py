import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_behavior_clone_detour_bridge as model


def test_distinct_axis_distances_and_mass():
    row = model.screen([56,18,1.5], dict(bore_mm=[57,97], margins={"mass_g":6}, assembled_mass_g=194), 2700)
    assert row["nearest_end_material_to_elbow_axis_mm"] == 30.5
    assert row["nearest_end_material_to_wrist_axis_mm"] == pytest.approx((30.5**2 + 26.5**2)**.5)
    assert row["pair_rib_mass_g"] == pytest.approx(2*.003*.012*.047*2700*1000)
    assert not row["passes_mass"]


def test_archived_cases_and_failures():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-bridge-v1.json"
    doc = model.study()
    assert doc == json.loads(path.read_text())
    statuses = [r["passes_all_mass_cases"] for r in doc["rows"]]
    assert (statuses.count(True), statuses.count(False), statuses.count(None)) == (3, 1, 5)
    for row in doc["rows"]:
        for case in (row["cases"] or {}).values():
            assert case["residual_mass_g"] == pytest.approx(200 - case["assembled_mass_g"])
