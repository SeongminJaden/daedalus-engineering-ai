import numpy as np
import pytest
from PIL import Image

from scripts.audit_app_texture_pyramid import compare, compare_images
from scripts.audit_app_stress_texture import reference
from scripts.bind_beta_evidence_receipt import bind
from tests.test_bind_beta_evidence_receipt import fixture


def test_multiscale_identity_inversion_and_loss():
    y, x = np.indices((512, 512))
    pixels = (((x // 16 + y // 16) % 2) * 200 + 20).astype(np.uint8)
    rgb = np.repeat(pixels[:, :, None], 3, axis=2)
    source = Image.fromarray(rgb)
    inverse = Image.fromarray(255-rgb)
    flat = Image.fromarray(np.full_like(rgb, 120))
    identity = compare_images(source, source)
    inverted = compare_images(source, inverse)
    lost = compare_images(source, flat)
    assert all(r["mean_absolute_rgb_error"] == 0 for r in identity["levels"])
    assert all(r["edge_energy_ratio"] == pytest.approx(1) for r in identity["levels"])
    assert inverted["levels"][-1]["edge_cosine"] == pytest.approx(-1)
    assert inverted["levels"][-1]["reversed_strong_edges"] > 0
    assert lost["levels"][-1]["lost_strong_edges"] == lost["levels"][-1]["source_strong_edges"]
    with pytest.raises(ValueError):
        compare_images(source, Image.new("RGB", (256, 256)))


def test_pinned_source_and_receipt_binding():
    source = reference("surface-128-512.glb")
    r = compare("stress-base", source)
    assert r["status"] == "measured"
    assert [row["size"] for row in r["levels"]] == [64, 128, 256, 512]
    assert all(row["mean_absolute_rgb_error"] == 0 for row in r["levels"])
    p, receipt = fixture()
    p["schema"] = "daedalus.app_return_evidence.v1"
    p["measurement"] = dict(source_sha256="a"*64, supplied_sha256="b"*64)
    receipt["track"] = "app"
    p["texture_pyramid"] = dict(source_sha256="a"*64, supplied_sha256="c"*64, status="measured")
    with pytest.raises(ValueError, match="texture_pyramid"):
        bind(p, receipt, "a"*64, "app")
    p["texture_pyramid"].update(supplied_sha256="b"*64, status="unresolved")
    assert "local_texture_pyramid_unresolved" in bind(p, receipt, "a"*64, "app")["blockers"]


def test_control_archive_reproduces():
    import json
    from pathlib import Path
    from scripts.check_app_texture_pyramid_control import audit

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-texture-pyramid-controls-v1.json"
    result = audit()
    assert result == json.loads(path.read_text())
    assert result["lower_resolution_surface"]["levels"][-1]["lost_strong_edges"] > 0
