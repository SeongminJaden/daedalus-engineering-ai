import json
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.seam_foreground import ROOT, study, witness
from scripts.workcell_seam_diagnostics import study as export


def test_foreground_gate_on_frozen_perturbations(tmp_path):
    target = tmp_path / "controls"
    export(target)
    report = study(target)
    assert report == json.loads((ROOT / "workcell-seam-foreground-v1.json").read_bytes())
    assert [p["reference_face"] for p in report["poses"]] == [24, 24, 408, 408]
    rows = report["results"]
    assert len(rows) == 124 and sum(r["valid"] for r in rows) == 100
    for r in rows:
        invalid = r["axis"] == "depth" and abs(r["offset_um"]) > 1
        assert r["valid"] is not invalid
        assert r["detected"] is (None if invalid else True)


def test_rejects_changed_reference_and_modified_face():
    ref = np.zeros((2, 3, 3))
    other = ref.copy()
    other[1, 0, 0] += 1e-6
    with pytest.raises(ValueError, match="No separate coplanar"):
        witness([SimpleNamespace(triangles=t) for t in (ref, other)], {"plane_y_m": 0})
