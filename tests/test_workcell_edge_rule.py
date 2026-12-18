import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_edge_rule import ROOT, choose, select, study, turn


def test_equal_lengths_distinct_rotations():
    nominal = np.indices((3,3)).reshape(2,-1).T.astype(float)
    observed = nominal.copy()
    observed[[0,8]] = nominal[[2,6]]
    edge = np.array([[0.,0.],[1.,0.]])
    assert choose(nominal,observed,edge,edge)["choice"] == 1
    assert choose(nominal,nominal,edge,edge)["choice"] == 0
    with pytest.raises(ValueError):
        turn(edge,edge*0)


def test_selection_before_collision_reads(monkeypatch):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    def reject(*args, **kwargs):
        raise AssertionError("Unexpected file read")
    with monkeypatch.context() as m:
        m.setattr(Path, "read_bytes", reject)
        decisions = select(raw,raw)
    result = study(raw,candidate=True)
    assert decisions == result["decisions"]["source"] == result["decisions"]["visual"]
    assert all(row["source"]==row["visual"] for row in result["cases"])


def test_archive_choices_and_margins():
    report = json.loads((ROOT/"workcell-edge-rule-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-diagonal-policy-v1.json").read_bytes())
    for key in ("source_sha256","visual_sha256","collision_sha256","diameter_mm"):
        assert report[key] == prior[key]
    for scored, original in zip(report["cases"],prior["cases"],strict=True):
        for label in ("source","visual"):
            selected = []
            for tray in original[label]:
                d = report["decisions"][label][tray["tray"]]
                assert d["choice"] == np.argmin(np.abs(d["signed_errors_urad"]))
                selected.append(tray["options"][d["choice"]])
            assert min(v["minimum_um"] for v in selected) == scored[label]["minimum_um"]
            assert sum(v["always_clear"] for v in selected) == scored[label]["always_clear"]
        assert not scored["visual"]["disagree"]
    assert [c["visual"]["always_clear"] for c in report["cases"]] == [20,20,16,12,0]
