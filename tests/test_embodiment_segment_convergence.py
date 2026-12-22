import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_segment_convergence as study


def test_frozen_knots_nested_grid_regression_and_negative_controls():
    doc = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-segment-convergence-v1.json"
    assert json.loads(json.dumps(doc)) == json.loads(path.read_bytes())
    measured = [s for r in doc["records"] for s in r["segments"] if s["grids"]]
    missing = [s for r in doc["records"] for s in r["segments"] if not s["grids"]]
    assert len(measured) == 16 and len(missing) == 4
    assert all(s["classification_changed"] is None and not all(s["source_success"]) for s in missing)
    assert all(s["classification_changed"] is False for s in measured)
    for s in measured:
        for metric in ("peak_timed_m","peak_cross_track_m"):
            peaks = [g[metric] for g in s["grids"]]
            assert peaks == sorted(peaks)
            assert s["grids"][-1]["gap_to_finest_"+metric] == 0
    missed, = [s for r in doc["records"] if r["strategy"]=="retarget" for s in r["segments"]
               if s["grids"] and not s["grids"][-1]["passes_historical_screen"]]
    assert missed["grids"][-1]["peak_timed_m"] == pytest.approx(.001023413485, abs=1e-12)
    assert missed["grids"][2]["gap_to_finest_peak_timed_m"] == pytest.approx(.23602676e-6)


def test_changed_inherited_sample_is_rejected():
    seg = study.segment
    old = seg.load(*study.SOURCE)["records"][0]
    trial, = [r for r in seg.load(*seg.SOURCE)["records"] if r["record_id"] == old["record_id"]]
    arm = seg.parent._changed_forearm_length(seg.parent.build_arm(),old["forearm_delta_m"])
    s = old["segments"][0]
    s["samples"][0]["timed_error_m"] += 1e-8
    with pytest.raises(ValueError, match="Inherited grid"):
        study.refine(arm, trial["reference"][:2], trial["target_base_m"][:2], s, .001)
