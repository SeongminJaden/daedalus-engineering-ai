import json

import numpy as np
import pytest

from scripts.jacket_separator_area import DATA, NX, NZ, areas, evaluate, study


@pytest.mark.parametrize("n",[16,32])
def test_integral_against_direct_rays(n):
    mask = np.random.default_rng(400).random(((NX+1)*n,(NZ+1)*n)) < .6
    result = areas(mask,n)
    for i,j in ((0,0),(1,4),(13,8),(15,15)):
        x,z = i*n//16,j*n//16
        assert result[i,j] == mask[x:x+NX*n,z:z+NZ*n].sum()/(n*n)


def test_guard_ties_and_calibration_split():
    area = np.full((16,16),10.0)
    area[::4,::4] = 0
    area[1,1],area[1,2] = 9.,8.99
    row = evaluate(area,np.full((16,16),31),10.,31)
    assert row["area_only"] == 2
    assert row["area_alerts_with_one_px2_guard"] == 1


def test_local_control_matches_source_and_archive():
    local = study(DATA/"jacket-separator-001.glb")
    report = json.loads((DATA/"jacket-separator-area-v1.json").read_bytes())
    for r,c in zip(report["rows"],local["rows"],strict=True):
        assert r["source"] == c["candidate"] == c["source"]
        assert r["source"]["area_alerts_with_one_px2_guard"] == 0
        assert r["candidate"]["area_alerts_with_one_px2_guard"] == 240
    assert sum(r["source"]["area_alerts"] for r in report["rows"]) == 720
