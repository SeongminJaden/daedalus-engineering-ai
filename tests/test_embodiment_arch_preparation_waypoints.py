import hashlib
import json

import numpy as np
from projects.manipulator import embodiment_arch_preparation_waypoints as study


def test_hashes_endpoints_and_failure_accounting():
    r = json.loads(study.ARCHIVE.read_bytes())
    raw = study.straight.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == r["source_sha256"]
    source = json.loads(raw)
    assert r["task"] == source["task"] and r["limits"] == source["limits"]
    for name, case in r["cases"].items():
        straight = source["cases"][name]["rows"]
        assert case["straight"]["failed_indices"] == source["cases"][name]["failed_indices"]
        assert not case["qualifying"]
        for candidate in case["candidates"].values():
            rows = candidate["rows"]
            assert len(rows) == 33 and rows[0] == straight[0] and rows[-1] == straight[-1]
            assert rows[0]["checks"]["holding"] is False
            assert candidate["interior_failed_indices"] == [i for i in range(1,32) if not all(rows[i]["checks"].values())]
            assert candidate["sampled_pass"] is False


def test_waypoint_geometry_and_independent_cad():
    r = json.loads(study.ARCHIVE.read_bytes())
    parent = study.straight.parent
    for name, case in r["cases"].items():
        arm = parent.bc._changed_forearm_length(parent.bc.build_arm(), -.02 if name == "short" else 0.)
        measure = parent.prior.physics.schedule.stock_evaluator(arm)
        for label, candidate in case["candidates"].items():
            rows = candidate["rows"]
            midpoint = (np.array(rows[0]["q_rad"])+rows[-1]["q_rad"])/2
            midpoint[1:3] += study.OFFSETS[label]
            np.testing.assert_array_equal(midpoint, rows[16]["q_rad"])
            np.testing.assert_array_equal((midpoint+rows[-1]["q_rad"])/2, rows[24]["q_rad"])
            pairs = measure(dict(q_rad=midpoint.tolist(), tick=16))["pairs"]
            assert len(pairs) == 10 and parent.bc._digest(pairs) == rows[16]["stock_sha256"]
            assert rows[16]["failed_pairs"] == [p for p in pairs if p["status"] != "positive_gap"]
