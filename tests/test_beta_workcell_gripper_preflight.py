import json
from pathlib import Path

import pytest

from scripts import preflight_app_gripper as app
from scripts import preflight_web_workcell_motion as web
from scripts.app_gripper_aperture import fixture


def test_workcell_source_preflight_is_reproducible():
    r = web.preflight()
    assert r == json.loads(Path("docs/physical_ai/web-workcell-motion-preflight-v1.json").read_bytes())
    assert r["source_geometry_preserved"] and r["channel_contract"]["status"] == "within_contract"
    assert not r["archived_exact_jobs"] and not r["archived_scene_check"]["matching_jobs"]
    assert not r["submission_authorized"] and not r["live_jobs_verified"]
    assert any(row["source_gap_mm"] == 0 for row in r["source_sampled_clearances"])


def test_gripper_preflight_rejects_modified_input():
    r = app.preflight()
    assert r == json.loads(Path("docs/physical_ai/app-gripper-preflight-v1.json").read_bytes())
    assert not r["submission_authorized"] and not r["cloud_device_verified"]
    with pytest.raises(ValueError, match="pinned"):
        app.preflight(fixture(close_m=.0005))
