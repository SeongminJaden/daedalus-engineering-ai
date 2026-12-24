import hashlib
import json

import numpy as np
from projects.manipulator import embodiment_arch_residual_preparation as study


def test_source_and_endpoint_load_parity():
    report = json.loads(study.ARCHIVE.read_bytes())
    raw = study.parent.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == report["source_sha256"]
    source = json.loads(raw)
    assert source["task"] == report["task"] and source["adapted_sha256"] == report["policy_sha256"]
    for name, case in report["cases"].items():
        parent = source["cases"][name]
        end = next(s for s in parent["starts"] if s["name"] == case["selected"])
        assert case["rows"][-1]["q_rad"] == end["ik"]["retarget_q_rad"]
        assert case["rows"][-1]["load"] == end["static"]
        assert case["rows"][-1]["stock_sha256"] == study.parent.bc._digest(end["stock"])


def test_discrete_roster_and_independent_midpoint_cad():
    report = json.loads(study.ARCHIVE.read_bytes())
    assert report["initial_q_rad"] == study.servo.source.fixture()["samples"][0]["q"]
    for name, case in report["cases"].items():
        rows = case["rows"]
        assert len(rows) == 33 and rows[0]["q_rad"] == report["initial_q_rad"]
        assert case["failed_indices"] == [i for i, r in enumerate(rows) if not all(r["checks"].values())]
        assert case["sampled_pass"] == (not case["failed_indices"])
        arm = study.parent.bc._changed_forearm_length(study.parent.bc.build_arm(), -.02 if name == "short" else 0.)
        midpoint = (np.array(rows[0]["q_rad"]) + rows[-1]["q_rad"])/2
        assert midpoint.tolist() == rows[16]["q_rad"]
        pairs = study.parent.prior.physics.schedule.stock_evaluator(arm)(dict(tick=16,q_rad=midpoint.tolist()))["pairs"]
        assert len(pairs) == rows[16]["pair_count"] == 10
        assert rows[16]["stock_sha256"] == study.parent.bc._digest(pairs)
        assert rows[16]["failed_pairs"] == [p for p in pairs if p["status"] != "positive_gap"]
