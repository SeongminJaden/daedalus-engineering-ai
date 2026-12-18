import json
import pytest

from projects.manipulator import embodiment_fixture_tracked_factorial as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_direction_interaction_and_mixed_design_rejection():
    def cell(arm, protocol, stress):
        return dict(design_sha256=arm, protocol=protocol, peak_hold={"absolute_root_normal_pa": {"value": stress}},
                    rigid_at_4s=dict(position_norm_m=0., angle_rad=0., speed_m_s=0.))
    cases = {arm + "_" + p: cell(arm, protocol, value)
             for arm, values in (("baseline", (7., 4.)), ("candidate", (9., 11.)))
             for p, protocol, value in zip(("blend", "replacement"), ("blended", "late_only"), values)}
    effects, interaction = study.contrasts(cases)
    assert effects["baseline"]["absolute_root_normal_pa"] == -3
    assert effects["candidate"]["absolute_root_normal_pa"] == 2
    assert interaction["absolute_root_normal_pa"] == 5
    cases["candidate_blend"]["design_sha256"] = "baseline"
    with pytest.raises(ValueError, match="matched arm"):
        study.contrasts(cases)


def test_frozen_cells_preserved_and_final_contrasts():
    report = json.loads((ROOT/"embodiment-fixture-tracked-factorial-v1.json").read_bytes())
    old = study.frozen("embodiment-fixture-tracked-update-v1.json", study.UPDATE_SHA)
    assert {k: report["cases"][k] for k in old["cases"]} == old["cases"]
    assert report["baseline_transfer_peak_witnesses_exact"] and report["baseline_rigid_replay_exact"]
    cases = report["cases"]
    for metric, interaction in report["candidate_minus_baseline_update_effect"].items():
        # Difference in arm contrasts at each protocol gives the same interaction.
        delta = {p:study.measurements(cases["candidate_"+p])[metric]-study.measurements(cases["baseline_"+p])[metric]
                 for p in ("blend", "replacement")}
        assert interaction == pytest.approx(delta["replacement"]-delta["blend"], abs=1e-12)
    assert cases["baseline_replacement"]["last_structural_sample"] is None
    assert cases["baseline_blend"]["last_structural_sample"]["time_s"] == 767/192
