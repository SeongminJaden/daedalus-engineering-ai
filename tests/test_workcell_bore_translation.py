import json

import numpy as np
import pytest

from scripts.workcell_bore_translation import HELD_OUT, NODE, ROOT, study, verdict


def test_directional_blind_spot_and_fixed_reference_axes():
    result = study()
    assert result == json.loads((ROOT / "workcell-bore-translation-v1.json").read_bytes())
    assert set(result["cases"]) == {NODE, HELD_OUT}
    assert result["translated_counts"] == {"X": {"detected": 8, "missed": 8, "clear": 4},
                                           "Z": {"missed": 16, "clear": 4}}
    for rows in result["cases"].values():
        assert len(rows) == len({(r["axis"], r["offset_um"]) for r in rows}) == 21
        for r in rows:
            offset = abs(r["offset_um"])
            assert (r["gap_um"] > 0) == (offset <= 10)
            assert bool(r["failed_indices"]) == (r["axis"] == "X" and offset >= 60)
            assert r["gap_um"] == pytest.approx(17 - offset, abs=.2)


def test_touching_is_not_clear_and_missing_gap_is_rejected():
    assert verdict(0, []) == "missed"
    assert verdict(.001, [1]) == "false_alarm"
    with pytest.raises(ValueError):
        verdict(np.nan, [])
