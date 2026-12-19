import json
from collections import Counter

import pytest

from scripts.workcell_tray_replay import ROOT, TARGETS, study


def test_identity_has_equal_margins():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert len(report["cases"]) == 40
    for r in report["cases"]:
        assert r["source"] == r["visual"]
        assert not r["visual"]["blocked"]


def test_shared_witness_preserves_limiting_target():
    saved = json.loads((ROOT/"workcell-tray-replay-v1.json").read_bytes())
    ref = json.loads((ROOT/"workcell-command-witness-v1.json").read_bytes())
    assert saved["visual_sha256"] == ref["visual_sha256"]
    for row,w in zip(saved["cases"],ref["records"],strict=True):
        assert all(row[k]==w[k] for k in ("tray","target","markers"))
        assert not row["source"]["blocked"]
        m = row["visual"]["margins_um"]
        assert m[TARGETS.index(row["target"])] == pytest.approx(w["replayed_um"],abs=1e-7)
        assert row["visual"]["blocked"] == [t for t,g in zip(TARGETS,m,strict=True) if g<=0]
    assert Counter(len(r["visual"]["blocked"]) for r in saved["cases"]) == {0:11,1:14,3:5,4:10}
