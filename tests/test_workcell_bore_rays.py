import json

import numpy as np
import pytest

from scripts.workcell_bore_rays import ROOT, ROSTER, compare, coverage, study


def test_identical_source_and_empty_failure_set():
    result = study((ROOT / "complex-workcell-001.glb").read_bytes())
    assert not result["matches_web_400"]
    assert result["candidate"]["counts"] == result["shared_counts"] == {"depth_pass_positive_gap": 36}
    assert result["candidate"]["coverage"]["full_fit_indices"] == []


def test_missing_depth_and_nonpositive_gap_are_independent():
    names = sorted(ROSTER)
    labels = np.array([[k, "bin-"+k.split("-")[1], "bin-"+k.split("-")[1], k] for k in names])
    ref = np.zeros(labels.shape)
    depth = ref.copy()
    depth[0, 2] = -np.inf
    gaps = dict.fromkeys(names, 1.)
    gaps[names[1]] = 0.
    row = compare((ref, labels), (depth, labels), gaps)
    assert row["counts"] == {"depth_pass_positive_gap":34, "depth_pass_nonpositive_gap":1,
                             "depth_fail_positive_gap":1}
    assert row["sites"][names[0]]["height_change_mm"][2] is None
    assert row["coverage"]["leave_one_tray_out"][0]["missed"] == [names[0]]
    gaps[names[1]] = np.nan
    with pytest.raises(ValueError, match="Nonfinite"):
        compare((ref, labels), (depth, labels), gaps)


def test_archived_gaps_and_held_out_failure():
    data = json.loads((ROOT / "workcell-bore-rays-400.json").read_bytes())["candidate"]
    previous = json.loads((ROOT / "workcell-comparison-400.json").read_bytes())["candidate"]
    assert data["sha256"] == previous["sha256"]
    assert {k:v["gap_um"] for k,v in data["sites"].items()} == pytest.approx(previous["bushings"]["radial_gap_um"])
    assert data["failed_per_ray"] == [8, 28, 26, 7]
    result = coverage(data["sites"])
    assert result == data["coverage"]
    assert result["full_fit_indices"] == [0, 1, 2]
    assert [r["missed"] for r in result["leave_one_tray_out"]] == [[], ["bushing-1-8"], [], []]
