from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_holdout as model


def test_excludes_both_extremes_without_leaking_held_out_side():
    cases = [[-50,70],[1,3],[2,5]]
    fold = next(model.evaluate([-10,0,10], cases))
    assert fold["subtract_mm"] == 3
    assert fold["residual_mm"] == [-53,67]
    with pytest.raises(ValueError):
        list(model.evaluate([0,0,10], cases))


def test_paired_shift_tradeoff():
    root = model.prior.ROOT
    raw = (root / "workcell-roller-pairs-v1.json").read_bytes()
    doc = model.study()
    assert doc == json.loads((root / "workcell-roller-holdout-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    a,b = [np.abs([[r[key] for r in t["folds"]] for t in doc["cases"]])
           for key in ("raw_mm","residual_mm")]
    assert a.shape == b.shape == (23,9,2)
    assert (a>.1).sum() == 41 and (b>.1).sum() == 6
    assert ((a<=.1)&(b>.1)).sum() == 4
    assert [r["roller"] for r,peak in zip(doc["cases"],b.max(axis=(1,2))) if peak>.1] == [14,17]
