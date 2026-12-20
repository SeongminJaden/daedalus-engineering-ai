from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_wall_profile_bias as s


def test_reading_parameter_changes_control_only(monkeypatch):
    fractions = (.35, 2/3, .96, 1.)
    class Stop(Exception):
        pass
    def capture(wall, **kwargs):
        assert wall == 5.94 and kwargs["controller_wall_mm"] == 5.96
        assert not kwargs["matched_controller"] and kwargs["velocity_phase"] == 0.
        assert kwargs["adoption_fractions"] == fractions and kwargs["adoption_updates"] == 4
        raise Stop
    monkeypatch.setattr(s.prior.pilot, "measure", capture)
    with pytest.raises(Stop):
        s.replay(fractions, indicated_mm=5.96)
    with pytest.raises(ValueError):
        s.study(1)


def test_failure_preserved_and_plant_change_rejected():
    old = s.prior.ref.frozen("embodiment-wall-profile-screen-v1.json", s.upper.LOWER_SHA)["cases"][0]
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    failed = deepcopy(old["trial"])
    failed.update(sample_count=30, joint_pass=False)
    failed["rigid"]["completed"] = False
    result = s.compare(old, failed, control)
    assert not result["verdict"]["all_pass"] and result["biased_minus_matched"] == {}
    failed["forearm_mass_kg"] += .001
    with pytest.raises(ValueError):
        s.compare(old, failed, control)


def test_negative_archive_and_deltas():
    d = json.loads((s.prior.ref.ROOT/"embodiment-wall-profile-bias-negative-v1.json").read_bytes())
    old = s.prior.ref.frozen("embodiment-wall-profile-screen-v1.json", s.upper.LOWER_SHA)
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    assert d["common_prefix_and_fit_verified"] and (d["actual_wall_mm"],d["indicated_wall_mm"]) == (5.94,5.92)
    assert d["reading_error_um"] == -20 and len(d["cases"]) == 2
    for case, matched in zip(d["cases"], old["cases"], strict=True):
        assert case == s.compare(matched, case["trial"], control)
        assert case["trial"]["run"]["width_height_wall_mm"] == [80,100,5.94]
        assert case["matched_verdict"]["all_pass"] and not case["verdict"]["all_pass"]
        assert case["verdict"]["tracking_pass"] and case["verdict"]["sampled_displacement_pass"]
        assert case["trial"]["support"]["effective_margin_nm_rad"] < 36500
        assert case["trial"]["rigid"]["dwell_pass"] and case["trial"]["rigid"]["clip_count"] == 0
