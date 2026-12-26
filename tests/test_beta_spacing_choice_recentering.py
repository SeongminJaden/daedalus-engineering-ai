import json
from pathlib import Path

import pytest

from scripts import choose_web_channel_spacing as web
from scripts import screen_app_gripper_recentering as app
from scripts import screen_web_workcell_channel_spacing as spacing


def test_channel_selection_and_bounds():
    d = web.audit()
    assert d == json.loads(Path("docs/physical_ai/web-channel-spacing-choice-v1.json").read_text())
    assert [r["status"] for r in d["options"]] == ["failed", "failed", "passed", "passed"]
    assert d["selected_sha256"] == d["options"][2]["sha256"]
    source, _ = spacing.build()
    assert spacing.digest(spacing.variant(source)) == d["selected_sha256"]
    with pytest.raises(ValueError, match="Unregistered"):
        spacing.variant(source, .008, .004)


def test_recentering_and_travel_limits():
    d = app.audit()
    assert d == json.loads(Path("docs/physical_ai/app-gripper-recentering-v1.json").read_text())
    assert sum(r["unaligned"]["passes"] for r in d["cases"]) == 3
    assert all(r["aligned"]["passes"] and r["aligned_margin_pass"] for r in d["cases"])
    assert not app.symmetric_interval([3., 3.])["passes"]
    assert not app.symmetric_interval([0., .5])["passes"]
    with pytest.raises(ValueError):
        app.symmetric_interval([float("nan"), 1.])
