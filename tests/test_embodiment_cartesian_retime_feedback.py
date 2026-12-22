import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_cartesian_retime_feedback as study


def test_exact_deadlines_sampling_and_command_saturation():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-retime-feedback-v1.json"
    report = json.loads(path.read_bytes())
    assert study.study() == report
    assert len(report["cases"]) == 4
    for case in report["cases"]:
        assert case["open_loop_status"] == "bounded"
        for run in case["runs"]:
            assert run["failure"] is None
            assert [s["time_s"] for s in run["sites"]] == [i*case["segment_s"] for i in range(3)]
            assert all(t["time_s"] == i/40 for i,t in enumerate(run["commands"]))
            for cmd in run["commands"]:
                np.testing.assert_allclose(cmd["applied_nm"],np.clip(cmd["requested_nm"],-10.,10.))
            assert run["sites"][0]["tracking_error_m"] == 0
            assert not run["passes_all"]
            assert all(s["error_m"] > .001 for s in run["sites"][1:])


def test_independent_replay_matches_archived_deadlines():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-retime-feedback-v1.json"
    c = json.loads(path.read_bytes())["cases"][0]
    parent = study.retime.policy.segments.load(*study.retime.SOURCE)
    route, = (r for r in parent["records"] if r["record_id"]==c["record_id"])
    bc = study.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),route["forearm_delta_m"])
    fresh = study.replay(arm,route["policies"][c["policy"]],c["segment_s"],400)
    for a,b in zip(fresh["sites"],c["runs"][0]["sites"],strict=True):
        np.testing.assert_allclose(a["error_m"], b["error_m"],rtol=1e-8,atol=1e-12)
