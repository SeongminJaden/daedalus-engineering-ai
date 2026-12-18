import json
import pytest

from projects.manipulator import embodiment_fixture_tracked_baseline as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_unmatched_arm_or_phase_rejected():
    cand = dict(role="candidate", task_sha256="test", velocity_phase=.5, physical_payload_kg=.55,
                replacement_minus_blend={"position_norm_m": .002})
    base = dict(cand, role="baseline", replacement_minus_blend={"position_norm_m": .001})
    assert study.interaction(cand, base)["position_norm_m"] == .001
    base["velocity_phase"] = 0
    with pytest.raises(ValueError, match="paired"):
        study.interaction(cand, base)


def test_archived_baseline_endpoints_and_signed_interaction():
    report = json.loads((ROOT/"embodiment-fixture-tracked-baseline-v1.json").read_bytes())
    base = report["baseline"]
    cand = study.frozen("embodiment-fixture-tracked-half-v1.json",study.CANDIDATE_SHA)
    assert base["role"] == "baseline" and base["velocity_phase"] == .5
    assert base["exact_prehold_samples"] == 384 and base["hold_entry_q_velocity_exact"]
    assert base["cases"]["blend"]["peak_by_period"]["transfer"] == base["cases"]["replacement"]["peak_by_period"]["transfer"]
    for key, value in report["candidate_minus_baseline_update_effect"].items():
        assert value == cand["replacement_minus_blend"][key]-base["replacement_minus_blend"][key]
    for metric,field in (("absolute_root_normal_pa","signed_root_normal_pa"),("tool_bend_m","tool_bend_m")):
        for row in base["cases"].values():
            peak=row["peak_by_period"]["hold"][metric]
            assert row["archive_replay_exact"] and peak["value"] == abs(peak["witness"][field])
