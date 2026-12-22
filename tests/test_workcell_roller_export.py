from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_export as model


def test_missing_patch_is_excluded_even_when_depth_is_finite():
    x = np.zeros((3, 9))
    x[1] = -46.
    assert model.evaluate(x, np.array([True, False, False])) is None
    assert model.evaluate(x, np.array([False, False, True])) is None
    assert model.evaluate(x, np.array([True, False, True]))["decision"] == "pass"
    assert model.evaluate(x, np.array([True, True, True]))["decision"] == "flag"


def test_export_ownership_and_retention():
    root = model.prior.ROOT
    doc = json.loads((root / "workcell-roller-export-v1.json").read_text())
    raw = (root / "workcell-web-400-pin-retention.jsonl").read_bytes()
    assert sha256(raw).hexdigest() == doc["labels_sha256"] == model.LABELS
    labels = {r["site"]: r["retained_at_three_sections"] for r in map(json.loads, raw.splitlines())}
    rows = doc["cases"]
    assert len(rows) == 24 and all(r["paired"] is None for r in rows)
    assert [r["roller"] for r in rows if r["available"]] == [13, 17, 23]
    for i, row in enumerate(rows):
        assert row["retained"] == [labels[f"pin-{i:02d}-{j}"] for j in range(2)]
        assert row["unfiltered_peak_mm"] > 22
        if row["roller_suffix_control"]:
            assert row["roller_suffix_control"]["decision"] == "flag"
            assert row["roller_suffix_control"]["reference_count"] == 1
    assert rows[12]["roller_suffix_control"] and not rows[12]["valid"][0]
