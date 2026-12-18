from copy import deepcopy

import pytest

from projects.manipulator import embodiment_fixture_phase as phase


def test_paired_scores_allow_changed_hold_including_failed_dwell():
    zero = phase.source()["cases"][0]
    shifted = deepcopy(zero)
    shifted["passed_sampled_task"] = False
    shifted["criterion"]["ever_qualified"] = False
    paired = phase.match(zero,shifted)
    assert paired["estimator_window_history_matches"] and paired["transfer_scores_match"]
    assert not paired["passed_sampled_task"] and paired["zero_phase"]["passed_sampled_task"]


@pytest.mark.parametrize("field",["raw_history_sha256","transfer_orientation_rms_rad","at_2s","role"])
def test_pair_rejects_pre_intervention_or_identity_mismatch(field):
    zero = phase.source()["cases"][0]
    shifted = deepcopy(zero)
    if field == "raw_history_sha256":
        shifted["fit"][field] = None
    else:
        shifted[field] = None
    with pytest.raises(ValueError):
        phase.match(zero,shifted)


def test_archive_hash_and_grid_validation(monkeypatch):
    monkeypatch.setattr(phase,"ZERO_SHA256","unexpected")
    with pytest.raises(ValueError,match="digest"):
        phase.source()
    with pytest.raises(ValueError,match="phase"):
        phase.case("candidate",.25)
