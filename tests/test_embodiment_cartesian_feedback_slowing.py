import json
from pathlib import Path

from projects.manipulator import embodiment_cartesian_feedback_slowing as study


def test_bounded_search_preserves_failures_and_stops_at_pass():
    def row(s,e):
        return dict(scale=s,worst_post_start_errors_m=[e,e],both_rates_pass=e<=.001)
    first = row(1,.01)
    for errors,expected in [
        ({2:.0009},[1,2]),
        ({2:.005,4:.0009,3:.002},[1,2,4,3]),
        ({2:.02,4:.0009},[1,2,4]),
        ({2:.005,4:.002},[1,2,4])
    ]:
        result = study.search(first,lambda s:row(s,errors[s]))
        assert [r["scale"] for r in result["trials"]] == expected
        pair = result["sampled_fail_pass_scale_pair"]
        if pair is not None:
            trials = {r["scale"]:r for r in result["trials"]}
            assert not trials[pair[0]]["both_rates_pass"] and trials[pair[1]]["both_rates_pass"]
        else:
            assert expected[-1] == study.SCALES[-1]


def test_frozen_baseline_and_real_trial_clocks():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-feedback-slowing-v1.json"
    doc = json.loads(path.read_bytes())
    original = study.base.retime.policy.segments.load(*study.SOURCE)
    assert len(doc["cases"]) == 4
    for case,prior in zip(doc["cases"],original["cases"],strict=True):
        assert case["reference_sha256"] == prior["reference_sha256"]
        assert case["trials"][0]["runs"] == prior["runs"]
        assert case["sampled_fail_pass_scale_pair"] is None
        assert [t["scale"] for t in case["trials"]] == [1, 2, 4]
        for t in case["trials"][1:]:
            assert not t["both_rates_pass"]
            assert all(r["clipped_commands"] == 0 and r["sites"][1]["passes"] == (t["scale"] == 2)
                       for r in t["runs"])
        for trial in case["trials"]:
            assert [r["plant_hz"] for r in trial["runs"]] == [400,800]
            assert trial["segment_s"] == case["segment_s"]*trial["scale"]
            for run in trial["runs"]:
                assert [s["time_s"] for s in run["sites"]] == [i*trial["segment_s"] for i in range(3)]
                assert all(c["time_s"]==i/40 for i,c in enumerate(run["commands"]))
                assert run["passes_all"] == all(s["error_m"] is not None and s["error_m"]<=.001 for s in run["sites"])


def test_twofold_short_clone_replay_from_frozen_reference():
    import pytest
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-feedback-slowing-v1.json"
    cases = json.loads(path.read_bytes())["cases"]
    c, = [r for r in cases if r["forearm_delta_m"] < 0 and r["policy"] == "clone"]
    trial, = [t for t in c["trials"] if t["scale"] == 2]
    parent = study.base.retime.policy.segments.load(*study.base.retime.SOURCE)
    route, = [r for r in parent["records"] if r["record_id"] == c["record_id"]]
    bc = study.base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_delta_m"])
    run = study.base.replay(arm,route["policies"]["clone"],trial["segment_s"],400)
    actual = [s["error_m"] for s in run["sites"]]
    assert actual == pytest.approx([s["error_m"] for s in trial["runs"][0]["sites"]],abs=1e-12)
