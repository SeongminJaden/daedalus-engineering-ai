import json
from pathlib import Path

from scripts.build_app_gripper_evidence import controls


def test_bound_gripper_evidence():
    result = controls()
    damaged = result["missing_tooth"]
    assert damaged["source_sha256"] == damaged["aperture"]["source_sha256"]
    assert damaged["supplied_sha256"] == damaged["aperture"]["supplied_sha256"]
    assert damaged["resources"]["supplied_minus_source"]["triangles"] == -12
    assert any(r["status"] == "outside_screen" for r in damaged["aperture"]["sections"])
    assert result == json.loads(Path("docs/physical_ai/app-gripper-evidence-v1.json").read_bytes())
