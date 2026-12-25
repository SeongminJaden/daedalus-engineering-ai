import json
from pathlib import Path

import pytest

from scripts.audit_app_return_resources import CASES, compare, controls, profile
from scripts.audit_app_stress_texture import reference
from scripts.build_app_return_evidence import packet


def test_resource_controls_reproduce():
    report = controls()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-return-resource-controls-v1.json"
    assert report == json.loads(path.read_text())
    assert report["identity"]["supplied_over_source"]["bytes"] == 1
    mesh = report["mesh_reduction"]["supplied_over_source"]
    texture = report["texture_reduction"]["supplied_over_source"]
    assert mesh["triangles"] < .03 and mesh["texture_pixels"] == 1
    assert texture["triangles"] == 1 and texture["texture_pixels"] < .02


def test_invalid_resources_are_unresolved():
    assert compare(CASES[0], b"bad")["status"] == "unresolved"
    with pytest.raises(ValueError):
        compare("unknown", b"")
    with pytest.raises(ValueError, match="Resource profile"):
        packet("smoke", b"", .1, resource_profile=True)


def test_resource_packet_is_bound_to_source():
    source = reference(CASES[0])
    report = packet("stress-base", source, 2, resource_profile=True)
    assert report["resource_profile"]["source_sha256"] == report["measurement"]["source_sha256"]
    assert report["resource_profile"]["supplied_sha256"] == report["supplied_sha256"]
