import json
import os
from pathlib import Path

import numpy as np

from scripts import check_workcell_motion_camera_transfer as study


def test_comparison_distinguishes_occlusion_from_depth():
    reference = (np.array([1., 2., np.inf]), np.array([True, False, False]))
    candidate = (np.array([1.001, 2., 3.]), np.array([True, True, False]))
    result = study.compare_observations(reference, candidate)
    assert result["hit_changes"] == 1 and result["visibility_changes"] == 1
    assert abs(result["max_visible_depth_delta_mm"]-1) < 1e-9


def test_registered_camera_transfer():
    path = os.getenv("MOTION_CAMERA_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    assert len(report["rows"]) == 2*len(study.VIEWS)*len(study.TIMES)*len(study.TRACKS)
    prior = json.loads((Path(__file__).resolve().parents[1] /
                        "docs/physical_ai/complex-workcell-motion-silhouette-v1.json").read_text())
    reference = {(r["view"], r["time_s"], r["node"]): r for r in prior["rows"]}
    for row in report["rows"]:
        old = reference[row["view"], row["time_s"], row["node"]]
        assert (row["source_hits"], row["source_visible"]) == (old["target_samples"], old["visible_samples"])
        assert row["source_hits"] > 0 and row["candidate_hits"] > 0
        assert row["source_visible"] <= row["source_hits"]
        assert row["candidate_visible"] <= row["candidate_hits"]
        assert row["hit_changes"] >= 0 and row["visibility_changes"] >= 0
