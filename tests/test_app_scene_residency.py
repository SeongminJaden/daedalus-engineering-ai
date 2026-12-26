import json
from pathlib import Path

import pytest

from scripts import screen_app_scene_residency as memory


def test_mip_chain():
    assert memory.mip_bytes(4, 2) == 4*(8+2+1)
    assert memory.mip_bytes(3, 1) == 4*(3+1)
    with pytest.raises(ValueError):
        memory.mip_bytes(0, 1)


def test_archive_and_scenarios():
    report = memory.audit()
    assert report == json.loads(Path("docs/physical_ai/app-scene-residency-v1.json").read_text())
    assert len(report["rows"]) == 18
    assert any(r["mip_rgba8_bytes"] > 0 for r in report["rows"])
    assert all(r["two_independent_copies_bytes"] == 2*r["single_scene_bytes"] for r in report["rows"])
