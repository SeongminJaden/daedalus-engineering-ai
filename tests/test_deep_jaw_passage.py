import json

import numpy as np
import pytest

from scripts.deep_jaw_passage import bridge, minima, study


def test_moving_obstruction_interior_bottleneck():
    # A 2 µm strip moves from the left to the right inside a 10 µm aperture.
    points = np.array([[0,0,-.002],[2e-6,0,-.002],[10e-6,0,.002],[8e-6,0,.002]])
    front = points[[[0,1,2],[0,2,3]]]
    result = minima(front,10e-6)
    assert result["total"]["width_um"] == pytest.approx(8.)
    assert result["widest"]["width_um"] == pytest.approx(4.)
    assert result["widest"]["z_mm"] == pytest.approx(0.,abs=1e-12)
    assert minima(front[::-1,::-1],10e-6) == result


def test_center_and_side_have_different_contiguous_openings(tmp_path):
    directory = tmp_path/"jaws"
    bridge.compare.bundle(directory)
    report = study(directory)
    assert report == json.loads((bridge.compare.ROOT/"workcell-deep-jaw-passage-v1.json").read_bytes())
    fractions = {"subdivision":(1,1),"partial":(.5,.5),"centered":(.5,.25),"bridge":(0,0)}
    assert len(report["results"]) == 8
    for row in report["results"]:
        w = row["width_um"]
        assert row["metrics"]["gap_um"] == pytest.approx([w]*3)
        for k,f in zip(("total","widest"),fractions[row["variant"]],strict=True):
            assert row["minima"][k]["width_um"] == pytest.approx(w*f)
