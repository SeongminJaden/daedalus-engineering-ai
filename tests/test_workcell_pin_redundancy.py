import json

import numpy as np

from scripts import workcell_pin_redundancy as model


def test_require_two_common_sites():
    errors = np.eye(3) * 2
    assert not model.vote(errors)
    errors[:, :2] = 1
    assert model.vote(errors)
    errors[1, 0] = np.nan
    assert not model.vote(errors)


def test_replay_from_archived_heights(monkeypatch):
    doc = json.loads((model.ROOT / "workcell-pin-redundancy-v1.json").read_text())
    heights = np.array(doc["heights_mm"])
    monkeypatch.setattr(model.fault.tilt.vertical, "reference",
                        lambda path, digest, points: heights[0 if path.name == "workcell.glb" else 2])
    assert model.study(model.ROOT) == doc
    rows = doc["cases"]
    assert len(rows) == 21
    assert rows[0]["clean"] and all(rows[0]["blocked"])
    assert all(not r["clean"] and not any(r["blocked"]) for r in rows[1:])
    assert [r["failed_layouts"] for r in rows if r["minus5"] or r["plus5"]] == [216, 360, 192, 360]
