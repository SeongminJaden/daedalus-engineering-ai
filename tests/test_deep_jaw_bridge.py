import json

import numpy as np
import pytest

from scripts.deep_jaw_bridge import closures, compare, study


def test_edge_crossing_inside_single_slab():
    # Two triangular fronts start to overlap halfway up without an intervening vertex.
    front = np.array([[[0,0,-.002],[0,0,.002],[1,0,.002]],
                      [[1,0,-.002],[1,0,.002],[0,0,.002]]])
    assert closures(front,1.) == [[0.,2.]]
    assert closures(front[::-1,::-1],1.) == [[0.,2.]]
    assert closures(front[:1],1.) == []  # Contact at a single point has zero length.
    with pytest.raises(ValueError):
        closures(front,0.)


def test_registered_bridge_and_half_width_controls(tmp_path):
    directory = tmp_path/"jaws"
    compare.bundle(directory)
    report = study(directory)
    assert report == json.loads((compare.ROOT/"workcell-deep-jaw-bridge-v1.json").read_bytes())
    assert len(report["results"]) == 6
    for row in report["results"]:
        metrics = row["metrics"]
        assert metrics["gap_um"] == pytest.approx([row["width_um"]]*3)
        assert metrics["triangles"] == (144 if row["variant"]=="subdivision" else 156)
        if row["variant"] == "bridge":
            assert row["closed_length_mm"] == pytest.approx(.4)
            assert row["closed_z_mm"][0] == pytest.approx([1.3,1.7])
        else:
            assert row["closed_z_mm"] == []
