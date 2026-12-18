from zipfile import ZipFile

import numpy as np
import pytest

from scripts.checker_junctions import PANEL, ROOT, junctions, measure


def test_polarity_and_missing_cells():
    checker = (1 - np.indices((4,4)).sum(axis=0)%2)*255.
    assert junctions(checker)["correct"] == 9
    inverted = junctions(255-checker)
    assert inverted["alternating"] == 9 and inverted["correct"] == 0
    checker[1,1] = np.nan
    assert junctions(checker)["unresolved"] == 4
    assert junctions(checker)["correct"] == 5


def test_stripes_are_not_junctions():
    stripes = np.tile([0,255]*16, (32,1))
    assert junctions(stripes)["alternating"] == 0
    assert junctions(np.full((32,32), 184))["alternating"] == 0


def test_offline_panel_is_white_at_lower_left():
    with ZipFile(ROOT/"app-workcell-001.zip") as archive:
        panel = archive.read("inspection-grid-4.glb")
    with pytest.raises(ValueError, match="digest|Unexpected"):
        measure(panel+b"x", PANEL, True)
    for row in measure(panel, PANEL, True)["phases"]:
        assert row["resolved_cells"] == 1024
        assert row["correct"] == row["alternating"] == 961
