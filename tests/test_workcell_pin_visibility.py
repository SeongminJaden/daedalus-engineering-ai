import json
import numpy as np
import pytest

from scripts.workcell_pin_visibility import ROOT, score, study


def test_missing_depth_is_separate_from_an_observed_failure():
    depth = np.array([[np.nan, 0.], [-np.inf, .001], [0., .0005], [0., -.001]])
    row = score(np.zeros_like(depth), depth, dict(a=1, b=-1, c=-1, d=1))
    assert row["counts"] == dict(unresolved=1, detected=1, missed=1, false_alarm=1)
    assert row["missing"] == 2 and row["failed"] == 2
    with pytest.raises(ValueError):
        score(depth, depth, dict(a=1, b=-1, c=-1, d=1))


def test_source_directions_preserve_shared_control():
    row = study((ROOT / "workcell-reuse-001.glb").read_bytes())
    assert not row["matches_web_400"] and row["closed"] == 36
    for layout in row["layouts"].values():
        assert layout["counts"] == {"clear": 36}
        assert layout["failed"] == layout["missing"] == 0


def test_archived_gap_and_depth_counts():
    row = json.loads((ROOT / "workcell-pin-visibility-400.json").read_bytes())
    ref = json.loads((ROOT / "workcell-bore-rays-400.json").read_bytes())["candidate"]
    assert row["candidate_sha256"] == ref["sha256"] and row["matches_web_400"]
    assert row["gaps_um"] == {k:r["gap_um"] for k,r in ref["sites"].items()}
    for k, n in (("pin_axes",114), ("pin_octagon",227), ("pin_normals",3582)):
        layout = row["layouts"][k]
        assert layout["counts"] == {"detected": 36} and layout["missing"] == 0
        assert sum(r["failed"] for r in layout["sites"].values()) == n == layout["failed"]
