import json

import numpy as np
import pytest

from scripts.workcell_centre_exchange import ROOT, exchange, study


def test_exchange_uses_independent_copies_and_keeps_target_hidden():
    base = np.zeros((4, 2))
    donor = np.array([[1., 0.], [np.nan, np.nan], [2., 0.], [3., 0.]])
    result = exchange(list("abcd"), base, donor, 1,
                      lambda x: dict(gap_um=3.5-x.sum(), drop=None))
    assert result["singles"]["flips"] == 0
    assert result["pairs"]["flips"] == 2
    assert result["pairs"]["smallest"]["sites"] == ["c", "d"]
    np.testing.assert_array_equal(base, 0)


def test_identity_has_no_flips():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not result["matches_web_400"]
    assert result["source_to_visual"] == result["visual_to_source"]
    for key in ("singles", "pairs"):
        row = result["visual_to_source"][key]
        assert row["flips"] == row["rejection_changes"] == 0
        assert row["largest"]["gap_um"] == row["smallest"]["gap_um"]


def test_baseline_matches_sweep_and_failure_pairs_are_minimal():
    result = json.loads((ROOT/"workcell-centre-exchange-v1.json").read_bytes())
    sweep = json.loads((ROOT/"workcell-transition-v1.json").read_bytes())
    for field in ("visual_sha256", "source_sha256", "collision_sha256", "target", "corrupt"):
        assert result[field] == sweep[field]
    for destination in ("source", "visual"):
        row = result["visual_to_source" if destination == "source" else "source_to_visual"]
        probe = sweep[destination]["probes"][0]
        assert probe["offset_um"] == -result["offset_xz_um"][1]
        assert row["initial"]["gap_um"] == pytest.approx(probe["gap_um"])
        assert row["singles"]["count"] == 35 and row["pairs"]["count"] == 595
        assert row["singles"]["rejection_changes"] == row["pairs"]["rejection_changes"] == 0
    forward = result["visual_to_source"]
    assert forward["singles"]["smallest"]["gap_um"] > 0
    assert len(forward["newly_blocked_pairs"]) == forward["pairs"]["flips"] == 3
    assert all("bushing-0-2" in r["sites"] and r["gap_um"] <= 0 for r in forward["newly_blocked_pairs"])
    assert result["source_to_visual"]["singles"]["flips"] == 5
