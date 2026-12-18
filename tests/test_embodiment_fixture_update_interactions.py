import json
import pytest

from projects.manipulator import embodiment_fixture_update_interactions as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_missing_cell_and_partial_endpoint_preserve_denominators():
    rows = study.frozen("embodiment-fixture-blend-matrix-v1.json", study.MATRIX_SHA)["cases"]
    rows = [r for r in rows if (r["task_id"], r["role"], r["velocity_phase"]) != ("panel_rows-02", "candidate", 0.)]
    r = next(r for r in rows if (r["task_id"], r["role"], r["velocity_phase"]) == ("panel_rows-01", "candidate", .5))
    r["late_only"]["at_4s"]["position_norm_m"] = None
    r["late_only"]["criterion"]["ever_qualified"] = False
    groups, signs = study.evaluate(rows)
    assert len(groups) == 4
    assert signs["position_norm_m"]["missing"] == 2
    assert signs["angle_rad"]["missing"] == 1
    assert groups[1]["arms"]["candidate"]["replacement"]["dwell"] is False
    assert not groups[2]["arms"]["candidate"]["cell_present"]
    assert groups[2]["arms"]["candidate"]["replacement"]["dwell"] is None
    with pytest.raises(ValueError, match="duplicate"):
        study.evaluate(rows + [rows[0]])


def test_reproduces_archive_and_tracks_different_signs():
    report = study.study()
    stored = json.loads((ROOT/"embodiment-fixture-update-interactions-v1.json").read_bytes())
    assert report == stored
    assert report["interaction_signs"]["position_norm_m"]["positive"] == 4
    assert report["interaction_signs"]["angle_rad"]["positive"] == 4
    assert report["interaction_signs"]["speed_m_s"]["observed_both_signs"]
    row02 = [g for g in report["groups"] if g["task_id"] == "panel_rows-02"]
    for role in ("baseline", "candidate"):
        assert row02[0]["arms"][role]["replacement_minus_blend"]["position_norm_m"] < 0
        assert row02[1]["arms"][role]["replacement_minus_blend"]["position_norm_m"] > 0
