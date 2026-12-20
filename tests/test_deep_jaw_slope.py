import json

import pytest

from scripts.deep_jaw_slope import PARENT, compare, screen, study, verify


def test_strict_threshold_and_replayed_witnesses():
    prior = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-route-v1.json",PARENT))
    report = study()
    assert report == json.loads((compare.ROOT/"workcell-deep-jaw-slope-v1.json").read_bytes())
    assert len(report["results"]) == 4
    for row in report["results"]:
        if row["length_mm"] == .8:
            assert row["status"] == "blocked" and not row["trials"]
            continue
        assert row["threshold_um_per_mm"] == pytest.approx(row["width_um"]*1.5)
        low,tie,high = row["trials"]
        assert low["path_zx_m"] is tie["path_zx_m"] is None
        source, = [r for r in prior["results"] if r["sha256"] == row["mesh_sha256"]]
        boxes = source["patch_bounds_xmin_xmax_zmin_zmax_m"]
        args = (high["path_zx_m"],boxes,boxes[1][1],source["probe_width_um"]*1e-6,.0004)
        assert verify(*args,high["limit_um_per_mm"]*.001)
        assert not verify(*args,tie["limit_um_per_mm"]*.001)


def test_whole_segment_and_contact_rejection():
    boxes = [[0.,.5,-.0007,-.0003],[.5,1.,.0003,.0007]]
    assert not verify([[-.003,.1],[.003,.1]],boxes,1.,.3,.0004,1e4)
    assert not verify([[-.003,.5],[-.0001,.5],[.0001,.2],[.003,.2]],boxes,1.,.3,.0004,1e4)
    assert screen(1.,boxes,.3,.0006)["status"] == "blocked"
    with pytest.raises(ValueError):
        screen(1.,boxes[:1],.3,.0004)
