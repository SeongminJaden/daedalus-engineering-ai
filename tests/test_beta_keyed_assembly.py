"""Regression controls for the keyed-assembly result evaluator."""
import json
from pathlib import Path
import zipfile

import pytest
import trimesh

from scripts.evaluate_beta_keyed_assembly import (
    CASE_RECORD,
    _load_mesh,
    _reference,
    evaluate,
)


def _reference_path(part: str, tmp_path: Path) -> Path:
    record = json.loads(CASE_RECORD.read_text())
    package = CASE_RECORD.parent / record["source_package"]
    with zipfile.ZipFile(package) as archive:
        data = archive.read(f"inputs/{part}.glb")
    path = tmp_path / f"{part}.glb"
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("part", ("shaft", "hub", "key"))
def test_identity_result_has_zero_sampled_error(part, tmp_path):
    candidate = _reference_path(part, tmp_path)

    report = evaluate(part, candidate)

    assert report["identity_bytes"] is True
    assert report["surface_distance"]["status"] == "sampled"
    assert report["surface_distance"]["max_um"] == pytest.approx(0.0, abs=1e-6)
    assert report["size_reduction_bytes"] == 0
    assert report["triangle_reduction"] == 0


def test_translation_control_crosses_clearance_scale(tmp_path):
    data, _, _ = _reference(CASE_RECORD, "shaft")
    mesh = _load_mesh(data, "Reference")
    mesh.apply_translation([0.0, 0.0, 30e-6])
    candidate = tmp_path / "translated.glb"
    candidate.write_bytes(
        trimesh.exchange.gltf.export_glb(trimesh.Scene(mesh)))

    report = evaluate("shaft", candidate)

    assert report["identity_bytes"] is False
    assert report["surface_distance"]["max_um"] == pytest.approx(30.0, abs=0.05)
    assert report["surface_distance"]["exceeds_clearance_scale"] is True
    assert report["bounds_delta_m"][0][2] == pytest.approx(30e-6, abs=1e-8)
