import json

import numpy as np
import pytest

from scripts.workcell_ring_grid import ROOT
from scripts.workcell_ring_stock import screen, study


def test_diameter_tolerance_is_halved_and_reserve_inclusive():
    record = screen(["a"], [[0, 0], [0, 100]], np.array([[30., 29.99]]), [19.2], 25, 10)
    assert record["candidates"][0]["failing_pairs"] == 1
    assert record["limiting_offset_xz_um"] == [0, 100]
    with pytest.raises(ValueError):
        screen(["a"], [[0, 0]], np.array([[np.nan]]), [19.2], 25, 10)


def test_nested_limits_and_archive():
    result = study()
    assert result == json.loads((ROOT/"workcell-ring-stock-v1.json").read_bytes())
    rows = result["settings"]
    assert [r["export_guided"]["candidates"][0]["passing_offsets"] for r in rows] == [1, 5, 10]
    for target in ("export_guided", "source_export_guided"):
        limits = [r[target]["max_nominal_diameter_mm"] for r in rows]
        assert limits[0] > limits[1] > limits[2]
