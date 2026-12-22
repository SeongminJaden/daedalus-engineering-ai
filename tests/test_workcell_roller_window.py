from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_window as model


def test_longest_keeps_ties_and_never_bridges_gaps():
    x = np.arange(6)
    errors = [.1,.05,.11,.1,.05,.2]
    assert model.longest(x,errors,.1) == [[0,1],[3,4]]
    assert model.longest(x,errors,.04) == []
    assert model.longest(x,errors,.05) == [[1],[4]]
    with pytest.raises(ValueError):
        model.longest([1,2,4],[.1]*3,.1)
    with pytest.raises(ValueError):
        model.longest(x,[np.nan]*6,.1)


def test_all_sites_and_pitches_at_shared_offsets():
    raw = (model.ROOT / "workcell-roller-placement-v1.json").read_bytes()
    doc = model.study()
    assert doc == json.loads((model.ROOT / "workcell-roller-window-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    cases = json.loads(raw)["cases"]
    assert len({(r["roller"],r["center_mm"]) for r in cases}) == 46
    worst = np.abs([r["shifts_by_pitch_mm"] for r in cases]).max(axis=(0,1))
    assert doc["cases"][-1]["peak_mm"] == worst.tolist()
    for row in doc["cases"]:
        for count, check in enumerate(row["windows"], 2):
            assert check["longest"] == [doc["offsets_mm"][:count]]
            assert all(x <= check["limit_mm"] for x in row["peak_mm"][:count])
            assert all(x > check["limit_mm"] for x in row["peak_mm"][count:])
