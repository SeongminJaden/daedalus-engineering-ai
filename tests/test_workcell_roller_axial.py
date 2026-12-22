from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_axial as model


def test_occluder_excludes_the_paired_union_only_on_affected_side():
    x = np.arange(-8,9)
    a = np.zeros_like(x, dtype=float)
    names = np.full(len(x), "body")
    other = names.copy()
    other[-1] = "pin"
    def sample(side):
        return model.measure("body", x, a, a, names, other, side, [0,-1])
    assert sample(1)["excluded"]
    assert sample(-1) == dict(excluded=False, shifts_mm=[0.,0.])


def test_axial_transfer_and_reproduction_of_selecting_patch():
    root = model.prior.ROOT
    raw = (root / "workcell-roller-window-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-axial-v1.json").read_text())
    assert doc["parent_sha256"] == model.PARENT == sha256(raw).hexdigest()
    assert doc["offsets_mm"] == [0,-1,-.875,-.75,-.625]
    rows = doc["cases"]
    assert len(rows) == 414 and not any(r["excluded"] for r in rows)
    central = {(r["roller"],r["center_mm"]): r for r in rows if r["axial_mm"] == 0}
    baseline = json.loads((root / "workcell-roller-placement-v1.json").read_text())
    for row in baseline["cases"]:
        new = central[row["roller"], row["center_mm"]]
        expected = np.array(row["shifts_by_pitch_mm"][-1])[[8,0,1,2,3]]
        np.testing.assert_allclose(new["shifts_mm"], expected, atol=1e-8, rtol=0)
    off = np.array([r["shifts_mm"] for r in rows if r["axial_mm"]])
    assert (abs(off)>.1).sum(axis=0).tolist() == [67,41,42,52,52]
