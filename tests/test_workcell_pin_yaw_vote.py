from hashlib import sha256
import json

import pytest

from scripts import workcell_pin_yaw_vote as model


def test_unresolved_secondary_requires_measurement(monkeypatch):
    monkeypatch.setattr(model.area.yaw, "assess", lambda *args: {"bound_mm": 0.})
    with pytest.raises(ValueError, match="direct sampling"):
        model.evaluate(None, [0, 1, 2], None, None)


def test_paired_votes_and_resolution():
    raw = (model.area.ROOT / "workcell-pin-yaw-area-v1.json").read_bytes()
    doc = json.loads((model.area.ROOT / "workcell-pin-yaw-vote-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    rows = doc["cases"]
    assert len(rows) == 28
    flips = {n: [] for n in (64, 128, 256, 512)}
    for row in rows:
        d = row["degrees"]
        assert row["shift_mm"] == [3.5 if d > 0 else -3.5, -3.5]
        for asset in ("source", "export"):
            assert min(row[asset]["other_bounds_mm"]) > 0
            for sample in row[asset]["samples"]:
                good = abs(sample["mean_mm"]) <= 1.
                assert sample["single"] == good
                assert sample["majority"] and sample["omit_one"] == [True, good, good]
                assert abs(sample["median_mm"]) < 1e-9
        for a, b in zip(row["source"]["samples"], row["export"]["samples"], strict=True):
            assert a["n"] == b["n"]
            if a["single"] != b["single"]:
                assert b["single"]
                flips[a["n"]].append(d)
    assert flips[256] == flips[512] == [-.27, .27]
    assert flips[64] == [-.27, .26, .27]
    assert flips[128] == [-.27, -.28, .27]
