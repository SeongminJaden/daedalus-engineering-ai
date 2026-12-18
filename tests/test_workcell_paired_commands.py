import json

import numpy as np

from scripts.workcell_paired_commands import ROOT, replay, study


def test_identity_has_no_mask_changes_or_clearance_flips():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not result["matches_web_400"]
    assert result["changes"] == []
    assert result["counts"]["both_blocked"] == 132
    assert result["different_masks"] == result["fixed_mask_losses"] == result["fixed_mask_gains"] == 0


def test_replay_masks_target_and_rejected_observation():
    x = np.indices((3, 3)).reshape(2, -1).T * .15
    measured = x + [.12, -.4]
    measured[[3, 7]] = np.nan
    np.testing.assert_allclose(replay(x, measured, 7, 3), x[7] + [.12, -.4], atol=1e-14)


def test_paired_export_reconciles_with_prior_blocked_commands():
    report = json.loads((ROOT/"workcell-paired-commands-v1.json").read_bytes())
    previous = json.loads((ROOT/"workcell-predictive-v1.json").read_bytes())
    assert report["matches_web_400"]
    for k in ("source_sha256", "collision_sha256", "visual_sha256", "diameter_mm"):
        assert report[k] == previous[k]
    case = next(c for c in previous["cases"] if c["offset_um"] == report["offset_um"])
    order = previous["site_order"]
    failures = {(order[r["site_index"]], tuple(r["direction_xz"]), order[j])
                for r in case["failed_trials"] for j in r["blocked_indices"]}
    seen = set()
    for row in report["changes"]:
        key = row["corrupt"], tuple(row["direction_xz"]), row["target"]
        assert key not in seen and key[0] != key[2]
        seen.add(key)
        assert (key in failures) == (row["visual_gap_um"] <= 0) == (row["source_gap_um"] > 0)
    assert len(seen & failures) == report["counts"]["visual_only_blocked"] == 80
    assert len(failures - seen) == report["counts"]["both_blocked"] == 43
    assert len(seen - failures) == report["counts"]["source_only_blocked"] == 89
    assert sum(report["counts"].values()) == case["commands"]
    assert report["flips_persisting_with_source_mask"] == 38
