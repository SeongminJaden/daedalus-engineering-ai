import json
from itertools import product

import pytest

from scripts.jacket_separator_fusion import DATA, PHASES, fuse, study, summary


def test_fusion_matches_phase_pair_enumeration():
    a = dict(offset_xz_mm=[1,0],alerts=17)
    b = dict(offset_xz_mm=[1,0],alerts=91)
    report = fuse([a],[b])
    pairs = list(product(range(PHASES),repeat=2))
    assert report["either_alerts"] == sum(x<17 or y<91 for x,y in pairs)
    assert report["both_alerts"] == sum(x<17 and y<91 for x,y in pairs)
    with pytest.raises(ValueError):
        fuse([a],[dict(b,offset_xz_mm=[0,1])])


def test_equal_area_is_not_flagged():
    row = dict(area_px2=[10.,11.],offset_xz_mm=[0,0],alerts=0)
    assert not summary([row],[row],11.)["frozen_limit_separates"]
    assert summary([row],[dict(row,area_px2=[8.,9.])],10.)["frozen_limit_separates"]


def test_source_subset_and_archive():
    local = study(DATA/"jacket-separator-001.glb")
    assert local["source"] == local["candidate"]
    assert local["candidate"]["either_alerts"] == 0
    archive = json.loads((DATA/"jacket-separator-fusion-v1.json").read_bytes())
    first,second = [v["summary"] for v in archive["views"]]
    assert first["separation_px2"] > 32 and first["frozen_limit_separates"]
    assert second["separation_px2"] < 0 and not second["frozen_limit_separates"]
    assert archive["candidate"]["either_alerts"] == archive["candidate"]["phase_pairs"] == 748800
    assert archive["candidate"]["both_alerts"] == 489600
