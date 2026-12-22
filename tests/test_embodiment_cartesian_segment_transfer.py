import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_cartesian_segment_transfer as study


def test_finite_chord_and_time_progress_are_distinct():
    origin, end = np.zeros(3), np.array([1.,0.,0.])
    assert study.line_distance(np.array([.25,0.,0.]), origin,end) == 0
    assert study.line_distance(np.array([2.,0.,0.]), origin,end) == 1
    assert study.line_distance(np.array([0.,1.,0.]), origin,origin) == 1


def test_paired_controls_failures_and_intermediate_witness():
    report = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-segment-transfer-v1.json"
    assert report == json.loads(path.read_text())
    records = report["records"]
    assert len({(r["record_id"],r["strategy"]) for r in records}) == len(records) == 12
    assessed = [s for r in records for s in r["segments"] if s["samples"]]
    assert len(assessed) == 16
    failures = [s for r in records if r["split"] == "negative_control" for s in r["segments"]]
    assert len(failures) == 4
    assert all(s["status"] == "unsolved_segment" and s["samples"] is None and
               s["knot_errors_m"][1] is None and s["knot_errors_m"][0] is not None for s in failures)
    retarget = [s for r in records if r["strategy"] == "retarget" for s in r["segments"] if s["samples"]]
    assert all(s["passes_knot_position"] for s in retarget)
    missed, = [s for s in retarget if not s["passes_sampled_position"]]
    assert missed["peak_timed_error_m"] == pytest.approx(.0010232, abs=1e-7)
    assert any(s["timed_error_m"] > .001 for s in missed["samples"][1:-1])
    for segment in assessed:
        assert len(segment["samples"]) == 101
        assert all(s["cross_track_m"] <= s["timed_error_m"]+1e-14 for s in segment["samples"])
