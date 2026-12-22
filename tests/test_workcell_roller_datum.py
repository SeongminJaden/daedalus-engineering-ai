import json

import numpy as np
import pytest

from scripts import workcell_roller_datum as model


def test_common_bias_cancels_but_individual_pin_error_remains():
    data = np.full((24, 3, 9), .6)
    data[0, 1, 2] += .4
    absolute, relative = model.residuals(data)
    assert np.all(absolute == .6)
    assert relative[0, 2] == pytest.approx(-.2)
    assert np.count_nonzero(relative) == 1
    with pytest.raises(ValueError):
        model.residuals(data[:, :2])


def test_paired_replay():
    doc = json.loads((model.camera.ROOT / "workcell-roller-datum-v1.json").read_text())
    assert doc == model.study()
    assert len(doc["cases"]) == 48
    for r in doc["cases"]:
        if r["method"] == "paired":
            assert not r["false_alarm"]
            misses = r["wrong_pivot"] and r["degrees"] == .05 and r["limit_mm"] == .5
            assert r["missed"] == (list(range(3, 12)) if misses else [])
        elif not r["wrong_pivot"] and r["bias_mm"]:
            assert len(r["false_alarm"]) == 24
