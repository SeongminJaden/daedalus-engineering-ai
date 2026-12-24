import json
import hashlib

import numpy as np
import pytest
from scipy.spatial import ConvexHull
from projects.manipulator import embodiment_shelf_clone_entry as study


def test_reproduction_and_stop_before_inference(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Policy inference after an unsupported request")
    monkeypatch.setattr(study.gate.adapter, "infer", forbidden)
    report = study.audit()
    assert (json.dumps(report, indent=2, sort_keys=True, allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()
    assert report["entry"]["decision"]["clone_response"] is None
    assert len(report["remaining_sites"]) == 2
    assert all(s["request"] is s["response"] is None and s["status"] == "blocked_by_entry_abstention"
               for s in report["remaining_sites"])
    assert report["policy_execution"] is report["policy_route_error_m"] is None


def test_signed_distance_and_reference_lineage():
    report = json.loads(study.ARCHIVE.read_bytes())
    for filename, digest in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent / filename).read_bytes()).hexdigest() == digest
    training = json.loads((study.ARCHIVE.parent / study.gate.adapter.bc.TRAIN).read_bytes())
    points = [np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in training["episodes"] for s in e["samples"]]
    planes = ConvexHull(points).equations
    request = report["entry"]["request"]
    delta = np.subtract(request["goal_xyz"],request["tool_xyz"])
    distance = max(planes[:,:3] @ delta + planes[:,3])
    assert distance == pytest.approx(report["entry"]["decision"]["max_signed_facet_distance_m"])
    assert distance > 0.05
    assert report["task"] not in report["training_families"]
    assert report["authored_reference"]["deadlines_s"] == [3,7.5,12]
    assert max(report["authored_reference"]["achieved_error_m"]) < 0.001
