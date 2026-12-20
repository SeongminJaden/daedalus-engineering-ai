from copy import deepcopy
import json
import pytest

from projects.manipulator import embodiment_fixture_section_wall_phase as s


def controls():
    return s.transfer.ref.frozen("embodiment-fixture-section-wall-transfer-v1.json", s.ZERO_SHA)["cases"]


def test_reject_unmatched_history_and_keep_failed_pair():
    zero = controls()[0]
    half = deepcopy(zero)
    half["prefit_prefix_sha256"] = "different"
    with pytest.raises(ValueError,match="trajectories"):
        s.paired(zero,half)
    half = deepcopy(zero)
    half["run"]["fit"]["raw_history_sha256"] = "different"
    with pytest.raises(ValueError,match="observations"):
        s.paired(zero,half)
    half.update(complete=False,prefit_prefix_count=92,joint_pass=False)
    half["run"]["fit"]=None
    comparison=s.paired(zero,half)
    assert comparison["half_minus_zero"] is None
    assert not comparison["common_prefix_verified"] and not comparison["half_joint_pass"]


def test_archive_controls_and_half_origin_deltas():
    data=json.loads((s.transfer.ref.ROOT/"embodiment-fixture-section-wall-phase-v1.json").read_bytes())
    assert data["velocity_phase"]==.5 and data["zero_origin_sha256"]==s.ZERO_SHA
    assert len(data["cases"])==2
    for zero,half,pair in zip(controls(),data["cases"],data["phase_comparisons"],strict=True):
        assert pair==s.paired(zero,half) and pair["common_raw_fit_history_and_timing_verified"]
        assert half["run"]["fit"]["mass_kg"] != zero["run"]["fit"]["mass_kg"]
        assert pair["half_minus_zero"]["peak_displacement_m"]==(
            half["peaks"]["displacement_m"]["displacement_m"]-zero["peaks"]["displacement_m"]["displacement_m"])
        assert half["reserve_pass"]==(half["nominal_upper_pass"] and half["effective_margin_nm_rad"]>=data["required_margin_nm_rad"])
