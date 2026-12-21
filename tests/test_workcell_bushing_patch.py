import json

import numpy as np
import pytest

from scripts import workcell_bushing_patch as model


def test_four_connected_signed_threshold():
    d = np.zeros((8,4))
    d[1,1] = d[2,1] = d[3,2] = -.51
    d[0,1] = -.5
    d[3,0] = .6
    r = model.summarize(d.ravel(),4)
    assert (r["components"],r["below"],r["above"]) == (2,3,1)
    assert r["largest"]["cells"]==2 and not r["largest"]["touches_edge"]


def test_planar_sampling_and_unique_region():
    data = json.loads((model.pixels.labels.ROOT/"workcell-bushing-patch-v1.json").read_text())
    parent = model.pixels.archive("workcell-depth-witnesses-v1.json",model.PARENT)
    assert data["parent_sha256"]==model.PARENT
    for row in data["rows"]:
        pitch = row["pitch_mm"]
        samples = model.grid(round(5/pitch))
        radius = np.linalg.norm(samples,axis=1)
        assert radius.min()>11 and radius.max()<18
        assert len(row["sites"])==36
        assert [k for k,v in row["sites"].items() if v["below"] or v["above"]]==["bushing-3-2"]
        site = row["sites"]["bushing-3-2"]
        assert site["components"]==1 and site["largest"]["touches_edge"]
        cells = site["largest"]["centers_xz_mm"]
        assert site["below"]==len(cells)
        assert site["largest"]["area_mm2"]==pytest.approx(len(cells)*pitch**2)
        assert len(row["witness_components"])==sum(r["queries"][0]["site"]=="bushing-3-2" for r in parent["rays"])
