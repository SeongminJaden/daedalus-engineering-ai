import json

import numpy as np
import pytest

from scripts.jacket_separator_registration import BORDER, DATA, NX, NZ, summarize, sweep
from scripts.jacket_separator_area import areas


def test_shifted_crops_against_direct_integration():
    n = 16
    mask = np.random.default_rng(400).random(((NX+17)*n,(NZ+17)*n)) < .7
    result = sweep(mask,n)
    test = np.ones((16,16),dtype=bool)
    test[::4,::4] = False
    for x,z in ((0,16),(16,0),(8,8),(7,10)):
        crop = mask[x*n:(x+NX+1)*n,z*n:(z+NZ+1)*n]
        assert np.array_equal(result[x,z],areas(crop,n)[test])
    with pytest.raises(ValueError):
        sweep(crop,n)


def test_guard_ties_and_nearest_change():
    x = np.ones((17,17,240))
    x[BORDER+1,BORDER,0] = 0
    x[0,0] = 0
    report = summarize(x,1)
    assert report["nearest_count_change"] == dict(offset_px=[1,0],alerts=1)
    assert report["boxes"][0]["alerts"] == 0
    assert report["boxes"][-1]["alerts"] == 241


def test_registration_archive():
    rows = json.loads((DATA/"jacket-separator-registration-v1.json").read_bytes())["rows"]
    assert len(rows) == 8
    for r in rows:
        box = {v["radius_px"]:v for v in r["source"]["boxes"]}
        assert box[5]["alerts"] == 0 and box[7]["alerts"] > 0
        candidate = {v["radius_px"]:v for v in r["candidate"]["boxes"]}
        weak = r["camera_z_m"] == .0915 and r["first_cable"] == 1
        assert (candidate[2]["min_alerts_at_one_offset"] == 0) == weak
        if weak:
            assert r["candidate"]["positive_x_alerts_z_zero"][:3] == [240,224 if r["samples_per_axis"]==16 else 240,0]
        else:
            assert candidate[8]["alerts"] == 69360
