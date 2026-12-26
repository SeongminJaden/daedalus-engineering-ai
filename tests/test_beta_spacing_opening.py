import json
from pathlib import Path

import pytest

from scripts import choose_app_gripper_opening as opening
from scripts import screen_web_workcell_channel_spacing as web
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_motion_contract import inspect


def test_channel_spacing_tradeoff():
    report = web.audit()
    assert report == json.loads(Path("docs/physical_ai/web-channel-spacing-control-v1.json").read_bytes())
    assert all(r["supplied_gap_mm"] >= 1.99 for r in report["clearance"])
    assert sum(r["source_gap_mm"] == 0 for r in report["clearance"]) == 2
    assert any(r["supplied_visible"] < r["source_visible"] for r in report["camera"])
    source, _ = web.build()
    shifted = web.variant(source)
    assert inspect(shifted)["status"] == "within_contract"
    a, b = tracks(source), tracks(shifted)
    for name in a:
        assert b[name][2][:, 2] == pytest.approx(a[name][2][:, 2] + .002)
        assert b[name][2][:, 1] == pytest.approx(a[name][2][:, 1])


def test_insertion_choice_keeps_margin_and_scope():
    report = opening.audit()
    assert report == json.loads(Path("docs/physical_ai/app-gripper-opening-choice-v1.json").read_bytes())
    assert report["selected_per_jaw_mm"] == .5
    assert not report["cases"]["0.25"]["insertion_screen_pass"]
    assert report["cases"]["0.5"]["worst_clearance_mm"] == pytest.approx(.5, abs=1e-4)
    with pytest.raises(ValueError):
        opening.opened(opening.aperture.fixture(), 1.)
