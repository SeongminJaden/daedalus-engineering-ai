import json
from pathlib import Path

from scripts import screen_app_stress_residency as study
from scripts.screen_app_scene_residency import mip_bytes


def test_archived_stress_scenarios():
    data = json.loads(Path("docs/physical_ai/app-stress-residency-v1.json").read_text())
    manifest = json.loads(Path("docs/physical_ai/app-stress-inputs-001.json").read_text())
    source = {r["file"]: r for r in manifest["cases"]}
    assert [r["name"] for r in data["rows"]] == list(study.FILES)
    for r in data["rows"]:
        assert r["sha256"] == source[r["name"]]["sha256"]
        assert r["glb_bytes"] == source[r["name"]]["bytes"]
        assert r["mip_rgba8_bytes"] == sum(mip_bytes(i["width"], i["height"]) for i in r["images"])
        assert r["single_scene_bytes"] == r["packed_geometry_bytes"]+r["mip_rgba8_bytes"]
        assert r["two_independent_copies_bytes"] == 2*r["single_scene_bytes"]


def test_regenerate_when_pinned_sources_are_present():
    import pytest
    from scripts.audit_app_stress_texture import DIRECTORY
    if not all((DIRECTORY / name).exists() for name in study.FILES):
        pytest.skip("Generate the pinned stress sources before replaying")
    assert study.audit() == json.loads(Path("docs/physical_ai/app-stress-residency-v1.json").read_text())
