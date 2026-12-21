import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_detour_setback as model


def test_trim_directions_and_positive_length():
    shape = (np.zeros(3), np.eye(3), np.array([.1, .02, .03]))
    center, _, half = model.trimmed(shape, .03, .01)
    assert (center - half)[0] == pytest.approx(-.07)
    assert (center + half)[0] == pytest.approx(.09)
    with pytest.raises(ValueError):
        model.trimmed(shape, .15, .06)


def test_archive_and_lower_grid_boundary():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-setback-v1.json"
    result = json.loads(path.read_text())
    assert result == model.study()
    assert len(result["designs"]) == 4
    for row in result["designs"]:
        study = row["result"]
        assert study["sample_count"] == 711
        for side in ("elbow", "wrist"):
            assert study[side]["previous"]["guarded_projection_gap_m"] <= 0
            assert study[side]["passing"]["guarded_projection_gap_m"] > 0
            assert study["combined"][side]["guarded_projection_gap_m"] > 0
