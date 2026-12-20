import json

import numpy as np
import pytest

from scripts.separator_intervals import DATA, study as intervals
from scripts.separator_phase import control, sensitivity, study


def test_wrap_overlap_and_unobstructed():
    assert sensitivity([[8,12],[21,24]],10)["detected_offsets_mm"]==[[0,4],[8,10]]
    assert sensitivity([[8,12],[21,24]],10)["false_clear_fraction"]==pytest.approx(.4)
    assert sensitivity([[7,17]],10)["false_clear_fraction"]==0
    assert sensitivity([],10)["false_clear_fraction"] is None
    for value in (0,-1,float("nan"),float("inf")):
        with pytest.raises(ValueError,match="opening"):
            intervals(b"",opening_mm=value)


def test_all_offsets_detect_broad_control():
    report=study(control())
    assert report==json.loads((DATA/"separator-phase-control-v1.json").read_bytes())
    assert all(g["false_clear_fraction"]==0 for c in report["cases"] for g in c["grids"])


def test_archived_spans_against_explicit_offsets():
    r=json.loads((DATA/"separator-phase-web-400-v1.json").read_bytes())
    count=10000
    for case in r["cases"]:
        spans=case["spans_mm"]
        for grid in case["grids"]:
            p=grid["pitch_mm"]
            assert sensitivity(spans,p)==grid
            if not spans:
                assert grid["false_clear_fraction"] is None
                continue
            offset=(np.arange(count)+.5)*p/count
            detected=np.zeros(count,dtype=bool)
            for left,right in spans:
                first=offset+p*np.ceil((left-offset)/p)
                detected |= first<=right
            assert (~detected).mean()==pytest.approx(grid["false_clear_fraction"],abs=len(spans)/count)
