from scripts.select_workcell_exposure_rate import select
from tests.test_workcell_exposure_error_screen import fixture


def test_selects_only_complete_qualifying_rate():
    report = fixture()
    assert select(report, .25, 1.)["selected_fps"] == 30
    report["rows"][0]["status"] = "unresolved"
    assert select(report, .25, 1.)["selected_fps"] == 60
    assert select(report, .25, .5)["selected_fps"] is None


def test_independent_caps_change_choice():
    report = fixture()
    for row in report["rows"]:
        if row["fps"] == 30:
            row["centroid_error_px"] = .5
    result = select(report, .25, 1.)
    assert result["selected_fps"] == 60
    assert result["options"][0]["status"] == "failed"


def test_frozen_spread_only_budget_can_choose_higher_rate():
    from scripts.prepare_complex_workcell_motion import build
    from scripts.compare_workcell_camera_exposure import compare

    _, frozen = build()
    comparison = compare(frozen)
    assert select(comparison, 20., .25)["selected_fps"] == 60
    assert select(comparison, .5, .25)["selected_fps"] is None
