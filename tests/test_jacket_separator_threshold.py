import json

import numpy as np
import pytest

from scripts.jacket_separator_threshold import DATA, NX, NZ, score, study, widths


def test_dense_widths_against_direct_sampling():
    n = 16
    mask = np.zeros(((NX+1)*n,(NZ+1)*n),bool)
    mask[:,125:590] = True
    mask[27:53,125:148] = False
    result = widths(mask,n)
    for i,j in ((0,0),(2,9),(5,12),(15,15)):
        direct = mask[i:i+NX*n,j:j+NZ*n].reshape(NX,n,NZ,n).sum(axis=(1,3))
        assert result[i,j] == (direct*2 >= n*n).sum(axis=1).min()
    mask[:,240:280] = False
    with pytest.raises(ValueError,match="Disconnected"):
        widths(mask,n)


def test_calibration_origins_are_excluded_and_ties_pass():
    values = np.full((16,16),31)
    values[::4,::4] = 1
    values[1,2] = 30
    assert score(values,31) == dict(min_px=30,max_px=31,flagged=1,count=240)


def test_source_subset_and_export_counts():
    control = study(DATA/"jacket-separator-001.glb")
    assert all(r["source"] == r["candidate"] and not r["source"]["flagged"] for r in control["rows"])
    data = json.loads((DATA/"jacket-separator-threshold-v1.json").read_bytes())
    assert [r["candidate"]["flagged"] for r in data["rows"]] == [224,240,0,240]
    assert [r["strict_separation_px"] for r in data["rows"]] == [0,1,0,1]
