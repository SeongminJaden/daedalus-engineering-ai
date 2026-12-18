import json
import pytest

from projects.manipulator import embodiment_fixture_tracked_pair as pair
from projects.manipulator.embodiment_fixture_load import ROOT


def test_reject_stale_witness_and_noncontiguous_trace():
    candidate = pair.frozen("embodiment-fixture-tracked-load-v1.json", pair.CANDIDATE_SHA)
    candidate["peak_by_period"]["hold"]["tool_bend_m"]["tick"] += 1
    with pytest.raises(ValueError, match="Peak witness"):
        pair.summarize(candidate)
    candidate["states"].pop()
    with pytest.raises(ValueError, match="768"):
        pair.summarize(candidate)


def test_compact_baseline_and_verified_candidate_comparison():
    report = json.loads((ROOT/"embodiment-fixture-tracked-pair-v1.json").read_bytes())
    baseline, candidate = report["baseline"], report["candidate"]
    source = pair.frozen("embodiment-fixture-tracked-load-v1.json", pair.CANDIDATE_SHA)
    assert candidate == pair.summarize(source)
    assert baseline["source_sha256"] == pair.REFIT_SHA and baseline["protocol"] == "late_only"
    assert baseline["sample_count"] == 768 and baseline["archive_replay_exact"]
    assert baseline["trace_sha256"] != candidate["trace_sha256"]
    for period, peaks in baseline["peak_by_period"].items():
        for metric, peak in peaks.items():
            witness = peak["witness"]
            field = "signed_root_normal_pa" if metric == "absolute_root_normal_pa" else metric
            assert peak["value"] == abs(witness[field])
            assert (witness["time_s"] < 2.) == (period == "transfer")
            assert report["baseline_minus_candidate_peak"][period][metric] == (
                peak["value"] - candidate["peak_by_period"][period][metric]["value"])


def test_baseline_peak_stress_from_independent_rigid_wrench():
    import numpy as np
    from projects.manipulator.embodiment_fixture_stress import corners
    from projects.manipulator.embodiment_fixture_wrench import wrench, frozen_arms
    from projects.manipulator.embodiment_fixture_load import load_spec

    report = json.loads((ROOT/"embodiment-fixture-tracked-pair-v1.json").read_bytes())
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    _, _, arm = next(entry for entry in frozen_arms() if entry[0] == "baseline")
    for period in report["baseline"]["peak_by_period"].values():
        sample = period["absolute_root_normal_pa"]["witness"]
        q, v, a = (np.array(sample[k]) for k in ("q_rad", "velocity_rad_s", "acceleration_rad_s2"))
        w = wrench(arm, q, v, a, report["physical_payload_kg"], spec["controller"]["known_payload_center_tool_m"])
        stress = corners(arm.link("forearm"), np.array(w["effective_force_n"]), np.array(w["effective_moment_nm"]))
        assert stress[tuple(sample["corner_yz_sign"])] == pytest.approx(sample["signed_root_normal_pa"], abs=1e-8, rel=0)
