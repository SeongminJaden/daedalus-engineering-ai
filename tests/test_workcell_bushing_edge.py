import json

import numpy as np
import pytest

from scripts import workcell_bushing_edge as model


def test_exclude_visibility_changes_and_connect_chamfer():
    names = np.full(80,model.SITE,dtype=object)
    names[0] = "bin-3"
    other = names.copy()
    other[0],other[1] = model.SITE,"bin-3"
    y = np.full(80,787.)
    y[0],y[2] = 740.,786.5
    depth = y.copy()
    depth[:5] -= 1
    row = model.analyze(1,(y,names),(depth,other))
    assert row["gained"] == row["lost"] == 1
    assert row["lip_cells"] == 2 and row["chamfer_cells"] == 1
    assert row["region_cells"] == 3 and row["touches_edge"]
    names[0] = "other"
    with pytest.raises(ValueError):
        model.analyze(1,(y,names),(depth,other))


def test_map_reproduces_previous_window():
    prior = model.pixels.archive("workcell-bushing-patch-v1.json",model.PARENT)
    result = json.loads((model.pixels.labels.ROOT/"workcell-bushing-edge-v1.json").read_text())
    assert result["parent_sha256"] == model.PARENT
    assert result["rows"][0]["seed_count"] == prior["rows"][-1]["sites"][model.SITE]["below"]
    for r in result["rows"]:
        assert r["lip"]+r["chamfer"]+r["bore"] == round(80/r["pitch_mm"]**2)
        assert r["lip_cells"]+r["chamfer_cells"] == r["region_cells"]
        assert not r["touches_edge"] and r["chamfer_cells"]>0
        assert r["region_area_mm2"] == pytest.approx(r["region_cells"]*r["pitch_mm"]**2)
