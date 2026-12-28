import json
from pathlib import Path

import numpy as np
import pytest

from scripts import gripper_pad_relief as relief


def test_archive_and_endpoints():
    report = relief.report()
    assert report == json.loads(Path("docs/physical_ai/gripper-pad-relief-v1.json").read_text())
    for name, blob in relief.pads.controls().items():
        left, right = relief.pads.teeth.jaw_sections(blob)
        rows = report["cases"][name]["budgets"]
        if name == "opposed":
            assert rows[0]["solution"] is None
            assert rows[1]["solution"]["peak_mm"] == pytest.approx(2.5)
            assert rows[2]["solution"]["peak_mm"] == pytest.approx(1.25)
        else:
            assert all(r["solution"]["peak_mm"] == 0 for r in rows)
        for row in rows:
            if (answer := row["solution"]) is None:
                continue
            offsets = np.array(answer["left_delta_mm"])
            assert np.count_nonzero(offsets) <= row["max_moving"]
            assert max(abs(offsets)) == answer["peak_mm"]
            for jaw in (left + offsets[:, None], right):
                for error in (-.25, .25):
                    center = relief.pads.CENTERS + answer["shift_mm"] + error
                    assert np.all(jaw[:, 0] <= center - 2 + 1e-10)
                    assert np.all(jaw[:, 1] >= center + 2 - 1e-10)


def test_immovable_and_short_support():
    left, right = relief.pads.teeth.jaw_sections(relief.pads.controls()["opposed"])
    assert all(r["solution"] is None for r in relief.corrections(right, left))
    left[0, 1] = left[0, 0] + 4.49
    assert all(r["solution"] is None for r in relief.corrections(left, right))
    with pytest.raises(ValueError):
        relief.corrections(left[:-1], right)
