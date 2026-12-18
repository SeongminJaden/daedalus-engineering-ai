import json

import numpy as np

from scripts.workcell_marker_pair import estimate
from scripts.workcell_marker_swap import ROOT, components, study


def test_quarter_turn_and_translation_are_separable():
    source = np.array([[2., 3.], [4., 3.]])
    exported = np.array([[5., 5.], [5., 7.]])
    target = np.array([4., 5.])
    end = estimate(source, exported, target)
    shift, turn = components(source, exported, target, end)
    np.testing.assert_allclose(shift, [2., 3.])
    np.testing.assert_allclose(turn, [-3., -1.])
    np.testing.assert_allclose(target + shift + turn, end)


def test_identical_source_has_zero_motion():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True, decompose=True)
    for row in result["rows"]:
        assert row["rotation_xz_um"] == row["midpoint_xz_um"] == [0., 0.]
        assert row["midpoint_only_gap_um"] == row["rotation_only_gap_um"] == row["gaps_um"][0]


def test_joint_losses_across_matched_commands():
    a,b = [json.loads((ROOT/f"workcell-marker-{name}-v1.json").read_bytes()) for name in ("swap","motion")]
    for key in ("source_sha256","visual_sha256","collision_sha256","coefficients_um","diameter_mm"):
        assert a[key] == b[key]
    for old,new in zip(a["rows"], b["rows"], strict=True):
        assert all(new[k] == v for k,v in old.items())
    subset = [r for r in b["rows"] if min(r["gaps_um"][:3])>0>=r["gaps_um"][3]]
    assert len(subset) == 6
    assert all(r["midpoint_only_gap_um"] < 0 for r in subset)
    assert sum(r["rotation_only_gap_um"] < 0 for r in subset) == 1
    assert sum(r["midpoint_only_gap_um"] <= 0 for r in b["rows"]) == 35
