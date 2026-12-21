import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_offset import row, CENTER, probe, PARENT


def test_reduced_radius_eliminates_false_positive():
    tri = CENTER+np.array([[[-1,-13.499,-1],[1,-13.499,-1],[0,-13.499,1]]])
    assert row(tri,0)["windows_mm"]
    for dx in (-.25,.25):
        result = row(tri,dx)
        assert result["uncorrected_hit"] and not result["windows_mm"]
    with pytest.raises(ValueError):
        row(tri,13.5)


def test_common_phase_union():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-offset.json").read_text())
    assert data["parent_sha256"] == PARENT
    parent = probe.archive("workcell-web-400-probe-height.json",PARENT)
    for key,samples in data["cases"].items():
        gaps = {s["lift_um"]:s["gap_um"] for s in parent["cases"][key]["samples"]}
        assert [s["lift_um"] for s in samples] == [6,7,8]
        for s in samples:
            assert s["gap_um"] == gaps[s["lift_um"]]
            assert not s["rows"][2]["windows_mm"]
            windows = [w for r in s["rows"] for w in r["windows_mm"]]
            assert bool(windows) == (s["gap_um"]<0)
            grid = np.arange(88)*4/88-2
            shifts = np.arange(10000)*4/880000
            hits = np.zeros(len(shifts),dtype=bool)
            for a,b in windows:
                z = shifts[:,None]+grid
                hits |= ((z>=a)&(z<=b)).any(axis=1)
            assert hits.mean() == pytest.approx(s["any_row_common_phase"]["fraction"],abs=.0004)
    assert sum(r["uncorrected_hit"] for r in data["cases"]["export"][-1]["rows"]) == 3
