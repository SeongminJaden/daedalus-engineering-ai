import json
import pytest

from projects.manipulator import embodiment_fixture_tracked_update as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_transfer_verifier_separates_preupdate_and_postupdate_torque():
    original = [dict(q_rad=[0.], velocity_rad_s=[0.], applied_nm=[0.], tick=i, time_s=i/192)
                for i in range(768)]
    replay = [dict(row) for row in original]
    replay[384]["applied_nm"] = [1.]
    assert len(study.verify_transfer(original, replay)) == 64
    replay[384]["velocity_rad_s"] = [.1]
    with pytest.raises(ValueError, match="entry"):
        study.verify_transfer(original, replay)
    replay[383]["applied_nm"] = [1.]
    with pytest.raises(ValueError, match="Pre-update"):
        study.verify_transfer(original, replay)


def test_archive_compares_two_update_laws_on_same_arm_and_keeps_missing_baseline():
    report = json.loads((ROOT/"embodiment-fixture-tracked-update-v1.json").read_bytes())
    c = report["cases"]
    new, blend, baseline = (c[k] for k in ("candidate_replacement", "candidate_blend", "baseline_replacement"))
    assert new["design_sha256"] == blend["design_sha256"] != baseline["design_sha256"]
    assert new["protocol"] == baseline["protocol"] != blend["protocol"]
    assert new["hold_controller_mass_kg"] != blend["hold_controller_mass_kg"]
    assert baseline["last_structural_sample"] is None
    assert new["last_structural_sample"]["time_s"] == 767/192
    assert new["rigid_at_4s"]["time_s"] == 4
    assert report["replacement_rigid_replay_exact"] and report["hold_entry_q_and_velocity_exact"]
    controls = study.frozen("embodiment-fixture-refit-matrix-v1.json", study.SECOND_SHA)
    for r in controls["cases"]:
        if r["velocity_phase"] == 0.:
            assert c[r["role"]+"_replacement"]["rigid_at_4s"] == r["refit"]["at_4s"]
    for name, values in report["replacement_minus"].items():
        for metric, difference in values["peak_hold"].items():
            assert difference == new["peak_hold"][metric]["value"] - c[name]["peak_hold"][metric]["value"]
