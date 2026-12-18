import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_length_rule import ROOT, choose, select, study


def test_length_cannot_detect_orientation():
    nominal = np.indices((3,3)).reshape(2,-1).T.astype(float)
    observed = nominal.copy()
    observed[[0,8]] = nominal[[2,6]]
    assert choose(nominal,observed)["choice"] == 0
    observed[8] += .1
    assert choose(nominal,observed)["choice"] == 1
    observed[0] = observed[8]
    with pytest.raises(ValueError):
        choose(nominal,observed)


def test_selection_reads_no_collision_file(monkeypatch):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    def reject(*args, **kwargs):
        raise AssertionError("Unexpected file read during selection")
    with monkeypatch.context() as m:
        m.setattr(Path, "read_bytes", reject)
        selected = select(raw,raw)
    r = study(raw,candidate=True)
    assert selected == r["decisions"]["visual"] == r["decisions"]["source"]
    assert all(c["source"] == c["visual"] for c in r["cases"])


def test_export_choices_replay_geometric_scores():
    old = json.loads((ROOT/"workcell-diagonal-policy-v1.json").read_bytes())
    report = json.loads((ROOT/"workcell-length-rule-v1.json").read_bytes())
    for k in ("source_sha256","visual_sha256","collision_sha256","diameter_mm"):
        assert old[k] == report[k]
    for c, r in zip(old["cases"], report["cases"], strict=True):
        for label in ("source","visual"):
            total = sum(t["options"][report["decisions"][label][t["tray"]]["choice"]]["always_clear"]
                        for t in c[label])
            assert total == r[label]["always_clear"]
    assert [c["visual"]["always_clear"] for c in report["cases"]] == [16,14,10,8,0]
