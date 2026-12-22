from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_deck as model


def test_common_change_cancels_and_preserves_sign():
    r = np.array([.4, .41])
    p = np.array([.6, .4])
    result = model.separate(r, p, .4)
    assert result["signed_peak_mm"] == pytest.approx(-.2)
    assert result["roller_only"] == "pass" and result["pin_only"] == "flag"


def test_split_reconstructs_all_parent_residuals():
    root = model.prior.prior.ROOT
    raw = (root / "workcell-roller-export-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-deck-v1.json").read_text())
    assert sha256(raw).hexdigest() == doc["parent_sha256"] == model.PARENT
    assert len(doc["deck_shift_mm"]) == 4 and np.ptp(doc["deck_shift_mm"]) < 1e-8
    assert [r["roller"] for r in doc["cases"]] == [12, 13, 17, 23]
    for r in doc["cases"]:
        parent = json.loads(raw)["cases"][r["roller"]]
        delta = np.array(r["roller_mm"]) - r["pin_mm"]
        assert np.argmax(abs(delta)) == r["peak_index"]
        assert abs(delta).max() == pytest.approx(parent["roller_suffix_control"]["peak_mm"])
        assert r["suffix_only"] == (r["roller"] == 12)
        assert r["roller_only"] == ("pass" if r["suffix_only"] else "flag")
        assert r["pin_only"] == ("abstain" if r["roller"] == 23 else "flag")
