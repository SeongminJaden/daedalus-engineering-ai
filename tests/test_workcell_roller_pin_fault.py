import json

import numpy as np
import pytest

from scripts import workcell_roller_pin_fault as model


def test_flip_intervals_cover_both_signs_and_unreachable_cases():
    errors = np.array([[.08, .09], [-.13, -.12], [-.2, .2], [.1, -.1]])
    assert model.flip_distance(errors, .5) == pytest.approx([.02, .06, np.inf, 0.])


def test_bias_and_missing_reference_replay():
    doc = json.loads((model.prior.camera.ROOT / "workcell-roller-pin-fault-v1.json").read_text())
    assert model.study() == doc
    assert len(doc["rows"]) == 4
    for row in doc["rows"]:
        assert row["comparisons"] == 96
        assert row["witness"]["roller"] == 2
        gain = .5 if row["other_present"] else 1.
        assert row["flip_distance_mm"] * gain == pytest.approx(.01272875)
        cases = {r["bias_mm"]: r for r in row["cases"]}
        assert cases[.02]["false_alarms"] == int(not row["other_present"])
        assert cases[-.05]["misses"] == int(not row["other_present"])
