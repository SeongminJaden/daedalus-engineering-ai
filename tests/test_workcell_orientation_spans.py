import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_orientation_spans import ROOT, decisions, sample, study


def test_threshold_and_unavailable_depth():
    assert decisions([5, 5.001, 0, 9]) == "0101"
    with pytest.raises(ValueError):
        decisions([np.nan])
    with pytest.raises(ValueError):
        sample({"a": None}, {"b": None})
    with pytest.raises(ValueError, match="WEB 400"):
        study(ROOT / "complex-workcell-001.glb")


def test_known_plane_with_shifted_bounds():
    def plane(start):
        return trimesh.Trimesh(vertices=[[x, .1*x, z] for x in (start, .04) for z in (-.04, .04)],
                               faces=[[0, 1, 2], [2, 1, 3]], process=False)
    data = sample({"a": plane(-.04)}, {"a": plane(-.12)})
    assert len(data) == 16
    np.testing.assert_allclose(list(data.values()), np.degrees(np.arctan(.1)), atol=1e-6)


def test_archived_persistence():
    data = json.loads((ROOT / "workcell-orientation-spans-v1.json").read_text())
    counts = data["counts_by_normals"]
    assert sum(sum(row.values()) for row in counts.values()) == 576
    assert sum(row.get("1111", 0) for row in counts.values()) == 47
    subset = data["depth_only_at_1_mm"]
    assert len(subset) == len({(r["name"], r["site"]) for r in subset}) == 21
    assert all(decisions(r["tilt_deg"]) == r["decisions"] and r["decisions"][1] == "1" for r in subset)
    assert [(r["name"], r["site"]) for r in subset if r["decisions"] == "1111"] == [("bushing-1-0", 13)]
