import json

import numpy as np
import pytest

from scripts import workcell_depth_witnesses as model


def test_deduplicate_after_cell_selection():
    parent = model.pixels.archive("workcell-instance-transfer-v1.json",model.PARENT)
    grouped = model.rays(parent["cases"])
    assert len(grouped)==15 and sum(map(len,grouped.values()))==17
    assert sum(q["grid_boundary"] for group in grouped.values() for q in group)==1
    archive = model.pixels.labels.ROOT/"workcell-depth-witnesses-v1.json"
    rows = json.loads(archive.read_text())["rays"]
    for (key,queries),row in zip(grouped.items(),rows,strict=True):
        assert row["queries"]==queries and row["xz_mm"]==list(map(float,key))
        assert row["signed_mm"]==pytest.approx(row["export"]["y_mm"]-row["source"]["y_mm"])
        for side in ("source","export"):
            assert 0 <= row[side]["nearest_other_mm"] <= abs(row["signed_mm"])+1e-9


def test_front_face_and_side_surface():
    flat = np.array([[0.,0.,0.],[1.,0.,0.],[0.,0.,1.]])
    wall = np.array([[0.,0.,0.],[0.,2.,0.],[0.,0.,1.]])
    tri = np.array([flat,flat+[0,2,0],wall])
    assert model.hit(tri,np.array([.1,.2]))["face"]==1
    assert model.nearest(tri,np.array([.1,1.,.2]),1.)==pytest.approx(.1)
    with pytest.raises(ValueError):
        model.hit(tri,np.array([.9,.9]))
