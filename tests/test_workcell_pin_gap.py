from hashlib import sha256
import json

import numpy as np
import pytest
import trimesh

from scripts import workcell_pin_gap as model


def test_strip_clipping_finds_interpolated_extremum():
    x,z = model.CENTER
    tri = np.array([[[x+.001,.8,z+.01],[x+.005,.8,z],[x+.006,.8,z-.01]]])
    edge = model.extrema(tri,.004)
    np.testing.assert_allclose(edge,[.0025,.004])
    tri[0,0,0] = x-.01
    with pytest.raises(ValueError,match="overlaps"):
        model.extrema(tri,.004)


def test_deck_gap_rejected():
    box = trimesh.creation.box(extents=[.005,.02,.005])
    box.apply_translation([model.CENTER[0],.73,model.CENTER[1]])
    with pytest.raises(ValueError,match="boundary"):
        model.deck_check(box)


def test_archived_clearance():
    root = model.fault.tilt.prior.ROOT
    data = json.loads((root/"workcell-pin-gap-v1.json").read_bytes())
    assert sha256((root/"workcell-pin-reference-fault-v1.json").read_bytes()).hexdigest()==data["parent_sha256"]==model.PARENT
    for asset in ("source","export"):
        for row in data[asset]:
            left,right = row["sides"]
            assert left["edge_offset_mm"][0]<0<right["edge_offset_mm"][0]
            for side in row["sides"]:
                assert abs(side["edge_offset_mm"][1])<=row["z_half_span_mm"]+1e-9
                assert side["probe_hits"]==["bench",side["name"]]
            assert row["lateral_limit_mm"]==min(-left["edge_offset_mm"][0],right["edge_offset_mm"][0])
            assert row["lateral_limit_mm"]>4.96
    assert data["export"][0]["lateral_limit_mm"]<data["source"][0]["lateral_limit_mm"]
