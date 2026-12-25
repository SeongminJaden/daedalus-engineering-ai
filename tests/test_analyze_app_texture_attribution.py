import io

import numpy as np
import pytest
import trimesh
from PIL import Image

from scripts.analyze_app_texture_attribution import analyze, classify, groups
from scripts.audit_app_spatial_texture import compare
from scripts.audit_app_stress_texture import reference
from scripts.bind_beta_evidence_receipt import bind
from tests.test_bind_beta_evidence_receipt import fixture


def test_cancellation_and_combined_terms():
    masked = classify([30, 0, 0], [-30, 0, 0], 2)
    assert masked["category"] == "masked" and masked["cancellation_levels"] == 60
    assert classify([2, 0, 0], [2, 0, 0], 2)["category"] == "combined_subthreshold"
    assert classify([9, 0, 0], [-3, 0, 0], 2)["category"] == "mixed"
    assert classify([0, 0, 0], [5, 0, 0], 2)["category"] == "mapping"


def test_groups_do_not_wrap_grid_edges():
    rows = [dict(x=i//17, y=i%17, category="clear", total_error=0, cancellation_levels=0)
            for i in range(289)]
    for i in (16, 17, 18):
        rows[i].update(category="image", total_error=5)
    assert sorted(r["probes"] for r in groups(rows)) == [1, 2]


def test_real_image_and_mapping_controls():
    blob = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    material = next(iter(scene.geometry.values())).visual.material
    material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    image = analyze(compare("surface-128-512.glb", scene.export(file_type="glb"), 2))
    assert image["status"] == "measured" and image["counts"].get("image", 0) > 0
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    mesh.visual.uv[:, 0] = 1-mesh.visual.uv[:, 0]
    screen = compare("surface-128-512.glb", scene.export(file_type="glb"), 2)
    mapping = analyze(screen)
    assert mapping["counts"].get("mapping", 0) > 0
    screen["rows"][0]["max_rgb_error"] = float("nan")
    assert analyze(screen)["status"] == "unresolved"


def test_receipt_rejects_mismatched_attribution():
    p, receipt = fixture()
    p["schema"] = "daedalus.app_return_evidence.v1"
    p["measurement"] = dict(source_sha256="a"*64, supplied_sha256="b"*64)
    receipt["track"] = "app"
    p["texture_attribution"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="measured")
    with pytest.raises(ValueError, match="texture_attribution"):
        bind(p, receipt, "a"*64, "app")


def test_control_archive_reproduces():
    import json
    from pathlib import Path
    from scripts.check_app_texture_attribution_control import audit

    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-texture-attribution-controls-v1.json"
    assert result == json.loads(path.read_text())
    assert result["identity"]["counts"] == {"clear": 289}
    assert result["image_flip"]["counts"].get("image", 0) > 0
    assert result["uv_flip"]["counts"].get("mapping", 0) > 0


def test_packet_attribution_includes_its_registered_measurement():
    from scripts.build_app_return_evidence import packet

    source = reference("surface-128-512.glb")
    result = packet("stress-base", source, 2, texture_attribution=True)
    assert result["texture_attribution"]["status"] == "measured"
    assert result["texture_attribution"]["counts"] == {"clear": 289}
    assert result["texture_attribution"]["supplied_sha256"] == result["supplied_sha256"]
    assert "texture_registration" in result
