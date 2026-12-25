from pathlib import Path
import zipfile

import pytest

from scripts.preflight_app_case import preflight
from scripts.plan_app_input_controls import ROOT


def source(name):
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        return archive.read(name)


def test_preflight_verifies_one_source_without_authorizing():
    report = preflight("smoke", source("conveyor-4.glb"), 134217728)
    assert report["proposal_status"] == "candidate"
    assert report["local_bytes_verified"] and not report["submission_authorized"]
    assert report["input_limits"]["below_reference_limits"]
    assert report["input_limits"]["triangles"] < report["input_limits"]["triangles_exclusive"]


def test_blocked_case_stays_blocked_after_integrity_check():
    report = preflight("roller", source("conveyor-16.glb"), 134217728)
    assert report["proposal_status"] == "awaiting_prerequisites"
    assert not report["submission_authorized"]


def test_wrong_or_corrupted_source_rejected():
    blob = source("conveyor-4.glb")
    for wrong in (source("conveyor-16.glb"), blob[:-1] + bytes([blob[-1] ^ 1])):
        with pytest.raises(ValueError, match="identity"):
            preflight("smoke", wrong, 134217728)
    with pytest.raises(ValueError, match="Unknown"):
        preflight("not-a-case", blob, 134217728)


def test_reference_limit_boundary_is_rechecked_from_bytes(monkeypatch):
    from scripts import audit_app_input_limits as limits

    blob = source("conveyor-4.glb")
    count = limits.inspect_glb(blob)["triangles"]
    monkeypatch.setattr(limits, "POLYGONS", count)
    with pytest.raises(ValueError, match="reference limits"):
        preflight("smoke", blob, 134217728)
