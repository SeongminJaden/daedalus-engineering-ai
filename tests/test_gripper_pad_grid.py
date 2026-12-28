import json
from pathlib import Path

import numpy as np

from scripts import gripper_pad_grid as grid


def test_grid_archive_and_error_corners():
    data = grid.report()
    assert data == json.loads(Path("docs/physical_ai/gripper-pad-grid-v1.json").read_text())
    for name, blob in grid.pads.controls().items():
        left, right = grid.pads.teeth.jaw_sections(blob)
        for n, row in enumerate(data["cases"][name]["solutions"]):
            if row is None:
                assert name == "opposed" and n == 0
                continue
            delta = np.array(row["left_steps"])
            assert np.count_nonzero(delta) <= n
            assert max(abs(delta)) == row["peak_steps"]
            for side in (left + delta[:, None] / 10, right):
                for build in (-.1, .1):
                    for err in (-.25, .25):
                        y = grid.pads.CENTERS + row["part_steps"] / 10 + err
                        assert np.all(side[:, 0] + build <= y - 2)
                        assert np.all(side[:, 1] + build >= y + 2)


def test_opposed_travel_lower_bound():
    left, right = grid.pads.teeth.jaw_sections(grid.pads.controls()["opposed"])
    result = grid.solve(left, right)
    assert [r["peak_steps"] for r in result[1:]] == [28, 14]
    # Independently enumerate every tooth setting at the next smaller caps.
    for budget, cap in ((1, 27), (2, 13)):
        moves = np.arange(-cap, cap + 1) / 10
        for tick in range(-30, 31):
            y = grid.pads.CENTERS + tick / 10
            fits = ((left[:, 0, None] + moves <= y[:, None] - 2.35) &
                    (left[:, 1, None] + moves >= y[:, None] + 2.35))
            assert not fits.any(axis=1).all() or np.count_nonzero(~fits[:, cap]) > budget
